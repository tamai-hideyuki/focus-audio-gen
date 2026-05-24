# Focus Audio Generator

脳科学のエビデンスに基づいた集中用音源を生成する Python スクリプト。
ADHD・注意困難者向けプロファイルで設計された 25 分（ポモドーロ 1 セット）の WAV を出力する。

## 生成される音源の構成

| レイヤー | 内容 | 根拠 |
|---|---|---|
| ブラウンノイズ | −20 dB ベースノイズ | 確率共鳴による注意補助（Söderlund理論） |
| 音楽パッド | 14→16 Hz 振幅変調コードパッド | β帯AMによる聴覚皮質位相同調（Woods 2024） |
| 合成雨音 | フィルタリングノイズ + ランダム水滴 | 1/f 自然音による注意回復（Kaplan ART） |

> 理論的背景の詳細は [docs/THEORY.md](docs/THEORY.md) を参照。

## セットアップ

Python 3.9 以上が必要。

```bash
# 仮想環境を作成・有効化
python3 -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

# 依存ライブラリをインストール
pip install -r requirements.txt
```

## 使い方

```bash
python prototype.py
```

`output/focus_25min_v1.wav` に 44,100 Hz / 16-bit ステレオ WAV が生成される（約 130 MB）。

生成には数秒〜十数秒かかる（マシン性能依存）。

## 出力ファイル

| ファイル | 説明 |
|---|---|
| `output/focus_25min_v1.wav` | 生成済みの音源（25 分、ステレオ） |

## 再生方法

```bash
# ターミナルで再生（macOS 標準コマンド）
afplay output/focus_25min_v1.wav

# バックグラウンドで再生
afplay output/focus_25min_v1.wav &

# 停止
kill %1

# GUI アプリで開く（QuickTime Player が起動）
open output/focus_25min_v1.wav
```

## 注意事項

- このプロファイルは **ADHD・注意困難者向け** に調整されている。定型発達者では白色/桃色ノイズが認知を低下させる可能性がある（メタ分析で g = −0.21）。
- ヘッドホンで長時間使用する場合は音量に注意（推奨: 45 dB 前後）。
- バイノーラルビートは使用していない（振幅変調の方が効果的かつ頑健なため）。

## ファイル構成

```
music/
├── prototype.py       # 音源生成スクリプト
├── requirements.txt   # 依存ライブラリ
├── output/            # 生成された WAV ファイル
└── docs/
    └── THEORY.md      # 脳科学的根拠のサーベイ
```
