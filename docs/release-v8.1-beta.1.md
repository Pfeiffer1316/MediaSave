[English](#english) · [한국어](#한국어) · [日本語](#日本語)

## English

**MediaSave 8.1 Beta 1 adds live download progress in a-Shell.** For posts with multiple photos or videos, you can see the current file number and its progress. YouTube video and audio tracks each have their own percentage, followed by a message while they merge. A separate message confirms when the shortcut reports that saving to Photos succeeded.

[Update from 8.0](https://raw.githubusercontent.com/Pfeiffer1316/MediaSave/v8.1-beta.1/downloads/AlbumSave-8.1.zip) · [Full installation](https://raw.githubusercontent.com/Pfeiffer1316/MediaSave/v8.1-beta.1/downloads/MediaSave-iOS-8.1.zip)

- **Updating from 8.0** — Unzip the update and replace only `MediaSave.py` directly under **On My iPhone → a-Shell**. Keep both shortcuts and the Scriptable script. The helper shortcut still displays 8.0.
- **What to test** — Share a longer video or a multi-photo post. The prefix `약` marks an estimate. If the total size is unknown, a-Shell shows the amount received. Small files may jump straight to 100%.
- **Going back to 8.0** — The beta uses the same folders and settings. To revert, replace `MediaSave.py` with the copy in the [8.0 installation ZIP](https://raw.githubusercontent.com/Pfeiffer1316/MediaSave/v8.0/downloads/MediaSave-iOS-8.0.zip).

Keep the `MediaSave` subfolder for temporary downloads only. Cleanup can permanently delete earlier files there.

## 한국어

**앨범에 저장 8.1 베타 1에서는 a-Shell에 다운로드 진행률이 표시됩니다.** 여러 항목을 받으면 `2/5 사진 다운로드 중… 42%`처럼 현재 순서와 파일별 진행률이 보입니다. YouTube는 영상과 음성을 따로 받는 경우 각각 진행률을 보여 주고, 이어서 병합 중임을 알립니다. 단축어에서 사진 앱 저장 결과가 돌아오면 저장 완료를 따로 표시합니다.

[8.0 사용자용 업데이트](https://raw.githubusercontent.com/Pfeiffer1316/MediaSave/v8.1-beta.1/downloads/AlbumSave-8.1.zip) · [전체 설치본](https://raw.githubusercontent.com/Pfeiffer1316/MediaSave/v8.1-beta.1/downloads/MediaSave-iOS-8.1.zip)

- **8.0에서 업데이트** — ZIP을 풀고 **나의 iPhone → a-Shell** 바로 아래에 `MediaSave.py`만 대치하세요. 단축어 두 개와 Scriptable 스크립트는 그대로 사용합니다. 보조 단축어 연결 화면에는 8.0이 표시됩니다.
- **테스트 방법** — 긴 영상이나 여러 장의 사진을 공유해 보세요. 예상 크기만 있으면 퍼센트 앞에 `약`이 붙고, 크기 정보가 없으면 받은 용량을 표시합니다. 작은 파일은 바로 100%가 될 수 있습니다.
- **8.0 복원** — 베타는 기존 폴더와 설정을 공유합니다. [8.0 설치 ZIP](https://raw.githubusercontent.com/Pfeiffer1316/MediaSave/v8.0/downloads/MediaSave-iOS-8.0.zip)에서 `MediaSave.py`만 꺼내 같은 위치에 대치하면 됩니다.

하위 폴더인 `MediaSave`는 임시 다운로드 전용입니다. 파일 정리 시 이 폴더의 이전 파일도 영구 삭제될 수 있습니다.

## 日本語

**MediaSave 8.1 ベータ 1 では、a-Shell でダウンロードの進み具合を確認できます。** 複数の写真や動画がある投稿では、何件目のファイルをダウンロードしているかと、その進捗率が表示されます。YouTube の映像と音声を別々に取得する場合は、それぞれの進捗率と、その後の結合処理の状況を表示します。ショートカットから「写真」への保存結果を受け取ると、保存完了をお知らせします。

[8.0 からのアップデート](https://raw.githubusercontent.com/Pfeiffer1316/MediaSave/v8.1-beta.1/downloads/AlbumSave-8.1.zip) · [新規インストール](https://raw.githubusercontent.com/Pfeiffer1316/MediaSave/v8.1-beta.1/downloads/MediaSave-iOS-8.1.zip)

- **8.0 からの更新** — ZIP を展開し、**このiPhone内 → a-Shell** 直下の `MediaSave.py` だけを置き換えます。既存のショートカット 2 個と Scriptable のスクリプトはそのまま使えます。補助ショートカットの接続確認画面には 8.0 と表示されます。
- **テスト方法** — 長めの動画や複数の写真がある投稿を共有してみてください。推定値には `약`（約）が付き、総容量が不明な場合は受信済みのデータ量を表示します。小さいファイルはすぐに 100% になることがあります。
- **8.0 に戻す場合** — ベータ版は既存のフォルダと設定を共有します。[8.0 のインストール用 ZIP](https://raw.githubusercontent.com/Pfeiffer1316/MediaSave/v8.0/downloads/MediaSave-iOS-8.0.zip) 内の `MediaSave.py` で同じ場所のファイルを置き換えてください。

`MediaSave` サブフォルダは一時保存専用です。クリーンアップ時に以前のファイルも完全に削除される場合があります。

---

**Check version · 버전 확인 · バージョン確認** (a-Shell)

```sh
python3 ~/Documents/MediaSave.py --check
```

[SHA-256](https://raw.githubusercontent.com/Pfeiffer1316/MediaSave/v8.1-beta.1/downloads/SHA256SUMS.txt) · [v8.0](https://github.com/Pfeiffer1316/MediaSave/releases/tag/v8.0)
