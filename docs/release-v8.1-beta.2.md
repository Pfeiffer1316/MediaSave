[English](#english) · [한국어](#한국어) · [日本語](#日本語)

## English

**MediaSave 8.1 Beta 2 highlights download and completion messages in a-Shell.** Light green marks the photo, video, or audio download in progress and the labels for setup, download, and Photos save completion. File numbers, percentages, counts, transfers to Photos, retries, and errors keep the terminal's normal text color.

[Update ZIP](https://raw.githubusercontent.com/Pfeiffer1316/MediaSave/v8.1-beta.2/downloads/AlbumSave-8.1.zip) · [Full installation](https://raw.githubusercontent.com/Pfeiffer1316/MediaSave/v8.1-beta.2/downloads/MediaSave-iOS-8.1.zip)

If you use 8.0 or 8.1 Beta 1, unzip the update and replace only `MediaSave.py` directly under **On My iPhone → a-Shell**. Keep both shortcuts and your Scriptable script. The `MediaSave` subfolder is for temporary files and may be cleared after saving.

Run the check below to preview the color on `MediaSave 8.1 준비 완료`. A track reaching 100% means that track has downloaded. The separate `사진 앱 저장 완료` message appears after the shortcut confirms the save.

## 한국어

**앨범에 저장 8.1 베타 2에서는 a-Shell의 다운로드 진행 문구와 완료 문구를 연두색으로 강조합니다.** 사진·영상·음성의 ‘다운로드 중’과 ‘준비 완료’, ‘다운로드 완료’, ‘사진 앱 저장 완료’에 적용됩니다. 파일 순번, 진행률, 개수, 사진 앱 전달 안내, 재시도와 오류 메시지는 기본색을 유지합니다.

[업데이트 ZIP](https://raw.githubusercontent.com/Pfeiffer1316/MediaSave/v8.1-beta.2/downloads/AlbumSave-8.1.zip) · [전체 설치 ZIP](https://raw.githubusercontent.com/Pfeiffer1316/MediaSave/v8.1-beta.2/downloads/MediaSave-iOS-8.1.zip)

8.0 또는 8.1 베타 1을 사용한다면 업데이트 ZIP을 풀고 **나의 iPhone → a-Shell** 바로 아래에 `MediaSave.py`만 대치하세요. 단축어 두 개와 Scriptable 스크립트는 그대로 사용합니다. 하위 폴더인 `MediaSave`는 임시 파일용이며 저장 후 파일이 삭제될 수 있습니다.

아래 점검 명령으로 `MediaSave 8.1 준비 완료`의 색을 바로 확인할 수 있습니다. 100%는 해당 파일의 다운로드가 끝났다는 뜻입니다. 사진 앱에 저장한 결과를 단축어가 돌려주면 `사진 앱 저장 완료`가 표시됩니다.

## 日本語

**MediaSave 8.1 ベータ 2 では、a-Shell のダウンロード中と完了のメッセージを黄緑色で強調します。** 写真・映像・音声のダウンロード中の表示と、準備、ダウンロード、写真アプリへの保存が完了したときの表示が対象です。ファイルの順番、進捗率、件数、写真アプリへの転送案内、再試行、エラーは標準の文字色で表示します。

[更新用 ZIP](https://raw.githubusercontent.com/Pfeiffer1316/MediaSave/v8.1-beta.2/downloads/AlbumSave-8.1.zip) · [新規インストール用 ZIP](https://raw.githubusercontent.com/Pfeiffer1316/MediaSave/v8.1-beta.2/downloads/MediaSave-iOS-8.1.zip)

8.0 または 8.1 ベータ 1 をお使いの場合は、更新用 ZIP を展開し、**この iPhone 内 → a-Shell** の直下にある `MediaSave.py` だけを置き換えてください。既存のショートカット 2 個と Scriptable スクリプトはそのまま使えます。`MediaSave` サブフォルダは一時ファイル用で、保存後にファイルが削除されることがあります。

下のコマンドで `MediaSave 8.1 준비 완료` の文字色を確認できます。100% は個々のファイルのダウンロード完了を示します。写真アプリへの保存を確認すると `사진 앱 저장 완료` が表示されます。

---

**Check · 설치 확인 · 動作確認**

```sh
python3 ~/Documents/MediaSave.py --check
```

[SHA-256](https://raw.githubusercontent.com/Pfeiffer1316/MediaSave/v8.1-beta.2/downloads/SHA256SUMS.txt) · [8.1 Beta 1](https://github.com/Pfeiffer1316/MediaSave/releases/tag/v8.1-beta.1) · [8.0](https://github.com/Pfeiffer1316/MediaSave/releases/tag/v8.0)
