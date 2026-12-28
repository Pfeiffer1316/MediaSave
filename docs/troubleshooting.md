# 설치 및 사용 문제 해결

## 설치 확인

a-Shell 일반판에서 실행합니다.

```sh
python3 ~/Documents/MediaSave.py --check
```

- **파일을 찾을 수 없음** — 파일 앱에서 `나의 iPhone → a-Shell → MediaSave.py`를 확인합니다. `MediaSave.py.txt`, `MediaSave 2.py`와 같이 이름이 바뀌지 않았는지 확인하세요.
- **yt-dlp 모듈 오류** — a-Shell에서 `pip install -U --progress-bar off yt-dlp` 실행 후 다시 확인합니다.
- **MediaSave7을 찾을 수 없음** — 설치된 보조 단축어 이름에 공백이나 숫자가 더 붙지 않았는지 확인합니다. 공유 없이 ‘앨범에 저장’을 한 번 실행하면 연결만 점검합니다.
- **저장 요청 확인 필요 / 복귀 정보 오류** — `MediaSave7.shortcut`과 `MediaSave.py`를 같은 8.0 배포본으로 대치합니다.
- **폴더 구성 오류** — 보조 단축어의 폴더 지정 위치는 `나의 iPhone → a-Shell → MediaSave`입니다. a-Shell mini, iCloud Drive, MediaSaveSessions는 선택하지 마세요.

## Instagram

일반 다운로드에서 미디어 정보를 확인할 수 없을 때 Scriptable의 `MediaSaveIG78`이 열릴 수 있습니다. 로그인이나 사이트 확인이 필요한 경우 사용자가 직접 완료해야 합니다. 로그인 후에는 원래 게시물을 보고 있는지 확인한 뒤 ‘완료’를 누르세요. 반복적으로 요청 제한 안내가 나오면 재시도를 중지하세요.

- 연결 확인은 Scriptable에서 `MediaSaveIG78`을 직접 실행하고 **연결 점검**을 선택합니다.
- 전송 동의와 삭제 동의는 별개입니다. 같은 화면에서 각각 다시 묻도록 설정할 수 있습니다.
- 접근 권한이 없거나 서비스가 파일을 제공하지 않으면 저장할 수 없습니다.

## YouTube

```sh
python3 ~/Documents/MediaSave.py --yt-last
```

마지막으로 완성된 MP4의 해상도와 프레임률을 보여 줍니다. 사진 앱 저장 여부는 사진 앱에서 영상을 열어 확인하세요. 4K 제공 여부는 콘텐츠, 계정, 기기 지원에 따라 달라집니다. 변환이 필요한 형식은 처리 시간이 길어지고 추가 저장 공간이 필요할 수 있습니다.

| 표시 | 확인할 사항 |
| --- | --- |
| `YT-FORMAT` | 일반 동영상 또는 쇼츠인지, 해당 계정에서 재생되는지 확인합니다. |
| `YT-VIDEO` / `YT-AUDIO` | 네트워크, 계정 권한, yt-dlp 버전을 확인합니다. |
| `YT-MP4` | a-Shell 일반판과 기기의 여유 저장 공간을 확인합니다. |
| `MS-INCOMPLETE` | 사진 앱에서 이번 작업의 모든 항목이 보이는지 확인합니다. 원본 파일은 유지됩니다. |
| `MS-SKIP` | 파일이나 폴더가 변경되었을 수 있습니다. 남아 있는 파일을 확인합니다. |

## 복귀만 시험하기

릴스나 쇼츠를 보다가 앱 전환기로 a-Shell로 이동합니다. 원하는 앱의 명령 **한 줄만** 실행하세요. 사진을 저장하거나 원본을 삭제하지 않습니다.

```sh
python3 ~/Documents/MediaSave.py --return-test IG
python3 ~/Documents/MediaSave.py --return-test YT
python3 ~/Documents/MediaSave.py --return-test X
```

앱이 설치되어 있는지와 iOS 앱 열기 권한을 확인합니다. 공유 메뉴가 남아 있으면 닫아 주세요. 앱이 피드를 갱신하면 시청 위치가 바뀔 수 있습니다.

## 문제 제보 시 주의

사용 중인 iOS 버전, MediaSave 버전, 서비스, 문제가 발생한 단계와 짧은 오류 코드를 적어 주세요. 공개 이슈에 쿠키나 계정 정보, 전체 명령, 실제 게시물 주소, 임시 미디어 URL 또는 이를 담은 화면을 게시하지 마세요.
