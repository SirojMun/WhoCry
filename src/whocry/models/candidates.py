"""Model kandidat pembanding dari referensi, dipakai pada tahap seleksi (scripts/screen_models.py).

Bentuk masukan dan keluarannya sama dengan models/nets.py: x [B, n_in, F] -> [B, n_out, n_targets].
"""

import torch
from torch import nn
from torch.nn import functional as F

from whocry.features.build import WIND_IDX


class DLinear(nn.Module):
    """Zeng dkk. (2023): tren (rata-rata bergerak) dan sisa masing-masing dipetakan linier, terpisah per target.

    Hanya melihat riwayat target itu sendiri. normalize_last=True menjadi NLinear: nilai terakhir dikurangkan
    dari masukan lalu ditambahkan lagi ke keluaran.
    """

    def __init__(self, n_in, n_out, n_targets, kernel=25, normalize_last=False):
        super().__init__()
        self.n_targets, self.kernel, self.normalize_last = n_targets, kernel, normalize_last
        shape = (n_targets, n_out, n_in)
        self.season = nn.Parameter(torch.full(shape, 1.0 / n_in))
        self.trend = None if normalize_last else nn.Parameter(torch.full(shape, 1.0 / n_in))
        self.bias = nn.Parameter(torch.zeros(n_out, n_targets))

    def forward(self, x):
        x = x[..., : self.n_targets]
        if self.normalize_last:
            last = x[:, -1:]
            return torch.einsum("bik,koi->bok", x - last, self.season) + self.bias + last
        pad = self.kernel // 2
        trend = F.avg_pool1d(F.pad(x.transpose(1, 2), (pad, pad), mode="replicate"), self.kernel, 1).transpose(1, 2)
        return (torch.einsum("bik,koi->bok", x - trend, self.season)
                + torch.einsum("bik,koi->bok", trend, self.trend) + self.bias)


class _Head(nn.Module):
    def __init__(self, hidden, n_out, n_targets, dropout):
        super().__init__()
        self.shape = (-1, n_out, n_targets)
        self.net = nn.Sequential(nn.Dropout(dropout), nn.Linear(hidden, n_out * n_targets))

    def forward(self, h):
        return self.net(h).view(self.shape)


class TCN(nn.Module):
    """Temporal convolutional network (Hewage dkk. 2020): konvolusi kausal berdilatasi 1, 2, 4, 8 dengan residual.

    Kepala keluaran hanya membaca jam terakhir, jadi tiap lapisan cukup dihitung di jam yang memengaruhinya.
    Hasilnya sama persis dengan konvolusi di semua jam, tetapi sekitar 2,5 kali lebih cepat di CPU.
    """

    def __init__(self, n_features, n_out, n_targets, hidden=64, layers=1, dropout=0.0, kernel=3):
        super().__init__()
        self.kernel = kernel
        self.dilations = [1, 2, 4, 8] * layers
        self.skip = nn.Conv1d(n_features, hidden, 1)
        self.convs = nn.ModuleList()
        for i, d in enumerate(self.dilations):
            self.convs.append(nn.ModuleList([
                nn.Conv1d(n_features if i == 0 else hidden, hidden, kernel, dilation=d),
                nn.Conv1d(hidden, hidden, kernel, dilation=d)]))
        self.dropout = nn.Dropout(dropout)
        self.head = _Head(hidden, n_out, n_targets, dropout)

    def _steps(self, n_in):
        """Jam yang dibutuhkan sebelum tiap lapisan dan sesudah lapisan terakhir, dihitung mundur dari jam terakhir."""
        need = [[n_in - 1]]
        for d in reversed([d for d in self.dilations for _ in range(2)]):
            need.append(sorted({t - j * d for t in need[-1] for j in range(self.kernel) if t >= j * d}))
        return need[::-1]

    def _conv(self, conv, h, have, want, d):
        """Konvolusi kausal di jam `want`; h [B, len(have), C] berisi jam `have`, jam sebelum jendela bernilai nol."""
        pos = {t: i for i, t in enumerate(have)}
        pick = torch.tensor([pos.get(t - j * d, len(have)) for t in want for j in range(self.kernel - 1, -1, -1)],
                            device=h.device)
        h = F.pad(h, (0, 0, 0, 1))[:, pick].reshape(len(h), len(want), -1)
        return F.linear(h, conv.weight.transpose(1, 2).flatten(1), conv.bias)

    def forward(self, x):
        need = self._steps(x.shape[1])
        for i, (d, pair) in enumerate(zip(self.dilations, self.convs)):
            h = x
            for conv, have, want in zip(pair, need[2 * i:], need[2 * i + 1:]):
                h = self.dropout(F.relu(self._conv(conv, h, have, want, d)))
            rest = x[:, [need[2 * i].index(t) for t in need[2 * i + 2]]]
            x = F.relu(h + (F.linear(rest, self.skip.weight[..., 0], self.skip.bias) if i == 0 else rest))
        return self.head(x[:, -1])


class CNNRNN(nn.Module):
    """CNN-LSTM / CNN-GRU (Uluocak & Bilgili 2023): konvolusi 1D sebagai penyaring sebelum lapisan rekuren."""

    def __init__(self, cell, n_features, n_out, n_targets, hidden=64, layers=1, dropout=0.0):
        super().__init__()
        self.conv = nn.Conv1d(n_features, hidden, 3, padding=1)
        self.rnn = {"lstm": nn.LSTM, "gru": nn.GRU}[cell](hidden, hidden, num_layers=layers, batch_first=True)
        self.head = _Head(hidden, n_out, n_targets, dropout)

    def forward(self, x):
        h = F.relu(self.conv(x.transpose(1, 2))).transpose(1, 2)
        return self.head(self.rnn(h)[0][:, -1])


class Seq2Seq(nn.Module):
    """LSTM encoder-decoder (Zaytar & El Amrani 2016); decoder memakai prediksinya sendiri langkah demi langkah."""

    def __init__(self, n_features, n_out, n_targets, hidden=64, layers=1, dropout=0.0):
        super().__init__()
        self.n_out, self.n_targets = n_out, n_targets
        self.encoder = nn.LSTM(n_features, hidden, num_layers=layers, batch_first=True)
        self.decoder = nn.LSTMCell(n_targets, hidden)
        self.out = nn.Sequential(nn.Dropout(dropout), nn.Linear(hidden, n_targets))

    def forward(self, x):
        _, (h, c) = self.encoder(x)
        h, c, y, ys = h[-1], c[-1], x[:, -1, : self.n_targets], []
        for _ in range(self.n_out):
            h, c = self.decoder(y, (h, c))
            y = self.out(h)
            ys.append(y)
        return torch.stack(ys, 1)


class Transformer(nn.Module):
    """Transformer encoder dengan posisi yang dipelajari; representasi jam terakhir -> 24 jam ke depan."""

    def __init__(self, n_in, n_features, n_out, n_targets, hidden=64, layers=1, dropout=0.0):
        super().__init__()
        self.embed = nn.Linear(n_features, hidden)
        self.pos = nn.Parameter(torch.randn(1, n_in, hidden) * 0.02)
        layer = nn.TransformerEncoderLayer(hidden, 4, 2 * hidden, dropout, activation="gelu",
                                           batch_first=True, norm_first=True)
        self.encoder = nn.TransformerEncoder(layer, layers + 1, norm=nn.LayerNorm(hidden), enable_nested_tensor=False)
        self.head = _Head(hidden, n_out, n_targets, dropout)

    def forward(self, x):
        return self.head(self.encoder(self.embed(x) + self.pos)[:, -1])


class WindGNN(nn.Module):
    """GRU per lokasi, lalu pertukaran pesan antarlokasi pada graf berarah angin dan graf jarak (IDW).

    Bobot sisi mengikuti arah angin seperti HighAir (Chen dkk. 2021) dan PM2.5-GNN (Wang dkk. 2020), dengan rumus
    upwind yang sama seperti varian S4. Satu batch harus berisi semua lokasi berurutan untuk tiap waktu.
    """

    def __init__(self, n_features, n_out, n_targets, graph, hidden=64, layers=1, dropout=0.0):
        super().__init__()
        for name, value in graph.items():   # ex, ey, inv_d, idw, wind_mean, wind_std
            self.register_buffer(name, torch.as_tensor(value, dtype=torch.float32))
        self.rnn = nn.GRU(n_features, hidden, batch_first=True)
        self.own = nn.ModuleList(nn.Linear(hidden, hidden) for _ in range(layers + 1))
        self.wind = nn.ModuleList(nn.Linear(hidden, hidden, bias=False) for _ in range(layers + 1))
        self.near = nn.ModuleList(nn.Linear(hidden, hidden, bias=False) for _ in range(layers + 1))
        self.head = _Head(hidden, n_out, n_targets, dropout)

    def edges(self, x):
        uv = x[:, :, -1, WIND_IDX] * self.wind_std + self.wind_mean           # [B, L, 2]
        cos = (uv[..., :1] * self.ex + uv[..., 1:] * self.ey) / (uv.norm(dim=-1, keepdim=True) + 1e-6)
        w = cos.clamp(min=0) ** 2 * self.inv_d
        s = w.sum(-1, keepdim=True)
        return torch.where(s > 0, w / s.clamp(min=1e-12), self.idw)           # [B, L, L]

    def forward(self, x):
        L = self.idw.shape[0]
        w = self.edges(x.view(-1, L, *x.shape[1:]))
        h = self.rnn(x)[0][:, -1].view(-1, L, self.rnn.hidden_size)
        for own, wind, near in zip(self.own, self.wind, self.near):
            h = h + F.relu(own(h) + wind(w @ h) + near(self.idw @ h))
        return self.head(h.flatten(0, 1))


def build_candidate(name, n_in, n_features, n_out, n_targets, graph=None, **hp):
    if name in ("dlinear", "nlinear"):
        return DLinear(n_in, n_out, n_targets, normalize_last=name == "nlinear")
    if name == "tcn":
        return TCN(n_features, n_out, n_targets, **hp)
    if name in ("cnn_lstm", "cnn_gru"):
        return CNNRNN(name[4:], n_features, n_out, n_targets, **hp)
    if name == "seq2seq":
        return Seq2Seq(n_features, n_out, n_targets, **hp)
    if name == "transformer":
        return Transformer(n_in, n_features, n_out, n_targets, **hp)
    if name == "gnn":
        return WindGNN(n_features, n_out, n_targets, graph, **hp)
    raise ValueError(f"model tidak dikenal: {name}")


CANDIDATES = ("dlinear", "nlinear", "tcn", "cnn_lstm", "cnn_gru", "seq2seq", "transformer", "gnn")
