# 소스와 배포 파일 검증

| 경로 | 내용 |
| --- | --- |
| [src/MediaSave.py](../src/MediaSave.py) | a-Shell에서 실행하는 원본 Python 파일 |
| [src/MediaSaveIG78.js](../src/MediaSaveIG78.js) | Scriptable에서 실행하는 JavaScript 원본 |
| [src/shortcuts](../src/shortcuts/) | 서명 전 단축어의 동작을 담은 XML 속성 목록 |
| [install](../install/) | 서명된 iOS 단축어 2개와 Scriptable 가져오기 파일 |
| [downloads](../downloads/) | 전체 설치용 ZIP, 업데이트 ZIP, SHA-256 목록 |

## 오프라인 시험

저장소 루트에서 Python 3.10 이상으로 다음 명령을 실행합니다. 테스트는 공개 서비스에 접속하지 않으며 삭제 시험은 임시 폴더에서만 수행합니다.

```sh
python3 -m unittest discover -s tests -v
```

## 패키지 만들기

```sh
python3 tools/package.py
python3 -m unittest discover -s tests -v
```

이 명령은 이미 서명된 단축어를 포함해 ZIP 두 개와 체크섬 파일을 다시 만듭니다. Scriptable 내보내기 파일과 JavaScript 원본이 일치해야 합니다. 단축어 소스를 수정했다면 새로 서명한 배포 파일로 교체해야 합니다. 패키지 도구에는 서명 기능이 없습니다. 현재 배포본은 Shortcuty로 서명했습니다. 다운로드하거나 사용자가 실행할 때 서명 서비스와 통신하지 않습니다.

배포 ZIP의 손상 여부는 macOS에서 아래와 같이 확인할 수 있습니다.

```sh
cd downloads
shasum -a 256 -c SHA256SUMS.txt
```

체크섬은 이 배포본의 파일과 일치하는지 확인하는 데 쓰입니다. 실제 iPhone에서 앱 간 권한, 대용량 파일 처리, SNS의 로그인 상태와 스크롤 유지 여부는 별도로 확인해야 합니다.
