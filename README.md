# MARIE MMD THEATER v1

실시간 PMX + VMD 기반 정적 공연 사이트. 서버측 연산, 외부 CDN, AI API, npm 설치가 필요 없습니다. WebGL2 하드웨어 렌더링 및 저화질 CPU 안전 모드를 포함합니다.

## 중요: 실제 마리 모델을 넣는 방법

현재 ZIP에는 **동작 검증용 마네킹**과 자체 제작 VMD 3종만 포함되어 있습니다. `Marie_Profile`은 비공개 저장소이며, 연결에서 데이터의 구조와 내용을 읽을 수 있었으나 약 15 MB의 원본 데이터를 이 ZIP 제작 환경으로 직접 복사할 수 없었습니다. 따라서 사용자 PC에서 원본을 변환하는 방식입니다. 원본은 변경하지 않습니다.

1. https://github.com/teamprotofelix/Marie_Profile 에 로그인한 상태로 `Code → Download ZIP`을 선택합니다. 또는 기존 `MARIE_3D.html`이나 `tools/data.js` 파일을 준비합니다.
2. 이 배포 ZIP을 압축 해제하고 원본 ZIP (또는 HTML/data.js)을 `prepare_marie.bat` 위로 끌어다 놓습니다. Python 3만 필요합니다. (직접 실행: `python tools/build_assets.py "C:\path\Marie_Profile-main.zip"`.)
3. `assets/models/marie/Marie.pmx`, `assets/models/marie/textures/`, `assets/motions/marie_1.vmd` ~ `marie_3.vmd`, `data.json`이 생성/갱신됩니다. 다음 실행부터 원본 외형이 기본 공연 모델입니다.
4. `start.bat`을 실행하면 http://127.0.0.1:8765/ 가 열립니다. 브라우저 주소창으로 접근하세요. `index.html` 더블클릭(file://)은 브라우저 보안 정책 때문에 지원하지 않습니다.
5. GitHub Pages에 `index.html`, `style.css`, `player.js`, `data.json`, `assets/`, `.nojekyll`을 같은 구조로 업로드합니다. 저장소 경로/커스텀 도메인 모두 상대 경로를 사용합니다. 모델 원본과 라이선스를 공개해도 되는지 반드시 확인하세요. `tools/`와 BAT 파일은 배포에 필요하지 않습니다.

## 공연 기능

- 첫 화면에서 무음으로 자동 재생. 음악 켜기 버튼을 눌러 120 BPM 자체 합성 음원과 동기화.
- Moonlight Steps / Crystal Groove / Starlight Finale: 각각 16초, 30fps, 루프 가능한 독자적인 키프레임 안무.
- 재생/일시정지, 이전·다음, 공연 선택, 위치 탐색, 반복, 배속, 카메라 자동 및 자유 조작, 조명 프리셋, GPU 렌더 해상도, 전체 화면.
- 모델의 정점 모프와 4개 골격 가중치의 GPU 스키닝, 원본 좌표 변환 및 VMD 베지어/쿼터니언 보간.
- 원본 모델 정보: 85,935 렌더 정점, 67개 골격, 57개 모프, 13개 재질. 변환기는 원본의 마리 스타일 메시/텍스처를 사용하며 5개 영향 가중치는 상위 4개로 축소 후 정규화합니다. UV와 Z 좌표는 PMX 관례에 맞춰 변환합니다. 원본 모프는 확장된 메시 정점으로 복제합니다. VMD는 원본 골격에 맞춘 대응 PMX와 짝으로 사용합니다.
- 브라우저에서 WebGL2를 만들 수 없으면 Canvas2D 안전 모드로 작동합니다. 이때 텍스처는 삼각형 평균 색상으로 근사하며 그래픽과 성능이 낮습니다.

## 출처와 라이선스

- Marie_Profile README 및 source/License.txt: 사용자가 제공한 원본 Maid.zip은 CC0 1.0/Public Domain. 기존 마리의 변경 외형은 해당 프로젝트에서 제작한 것으로 확인. 공개 호스팅은 저장소 소유자의 권리 및 별도 이용조건을 확인한 후 진행하십시오.
- https://mocap.cs.cmu.edu/subjects.php — 공개 모션 캡처의 현대무용 및 살사 분류 참고. 실제 데이터 파일을 다운로드하거나 재사용한 것은 아닙니다.
- https://mocap.cs.cmu.edu/search.php?subjectnumber=60 — 살사 동작 자료 목록.
- https://noname0310.github.io/babylon-mmd/docs/reference/understanding-mmd-behaviour/introduction-to-vmd-and-vpd/ — VMD 키프레임/보간 구조 참고.
- https://github.com/dskjal/OpenMMD/blob/main/docs/specification/pmx2.1-specification.md — PMX 구조 참고.
- https://github.com/dskjal/OpenMMD/blob/main/docs/specification/vmd-specification.md — VMD 구조 참고.
- 안무는 스텝, 체중 이동, 팔 스윙과 턴을 절차적으로 설계한 신규 동작입니다. 제3자 VMD 또는 상업 음원은 포함하지 않았습니다. 테스트 마네킹과 합성 비트도 새로 생성했습니다.

## 한계

원본 모델은 아직 직접 변환/시각 확인하지 못했습니다. 원본의 리그는 일반 MMD 표준과 다르므로 외부 VMD를 그대로 사용하기보다는 리타게팅이 필요합니다. VMD는 원본 PMX와 맞춤 골격 이름으로 생성합니다. 치마/머리카락 물리·충돌, 표준 MMD IK 평가, SDEF/QDEF 정밀 재현, 레이 트레이싱, Ray-MMD 효과는 미구현입니다. 이 사이트는 원본 전용 플레이어이며 범용 MMD 편집기가 아닙니다. 안무는 실제 모션캡처가 아니라 2관절 다리 IK와 수식 기반 FK입니다. 발 미끄러짐/의상 교차가 남을 수 있습니다.

## 테스트

- `python tests/test_assets.py`: 원본과 같은 구조의 합성 입력에서 PMX, 텍스처, VMD를 생성하고 루프 시작/끝과 쿼터니언 길이 검사.
- `node --check player.js`: JS 문법 검사.
- `tests/browser_test.py`: Chromium에서 CPU 안전 모드의 자동 재생, 일시정지, 탐색, 공연 전환, 음악 재생, 조명/카메라 제어, 모바일 레이아웃 검사 통과. 환경에서 실제 HTTP 접근 및 WebGL2 생성이 차단되어 테스트에서는 로컬 자산을 fetch 응답으로 주입했습니다. GPU 실기기와 실제 GitHub Pages 및 원본 마리 모델은 미검증입니다.
