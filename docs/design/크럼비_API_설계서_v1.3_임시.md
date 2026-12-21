# 크럼비(Crumbie) API 설계서

## 1. 문서 정보

| 항목 | 내용 |
|---|---|
| 문서명 | API 설계서 |
| 프로젝트명 | 크럼비(Crumbie) — AI 기반 반려동물 성장·건강 기록 관리 서비스 |
| 팀 | AIO 2기 2팀 · 팀 헬퍼 |
| 작성일 | 2026.12.20 |
| 버전 | v1.3.1 (임시) |
| 기술 스택 | Next.js, FastAPI, PostgreSQL, pgvector |
| 기준 문서 | 프로젝트 기획서 및 요구사항 정의서 v3.0.6(팀 검토안, 2026.12.20), 알림 및 일정 관리 정책 v3.0.6, DB 스키마 설계서 v1.4.1(임시) |
| 설계 범위 | P0·P1 기능의 API 81개 |

### 변경 이력

| 버전 | 날짜 | 작성자 | 변경 내용 |
|---|---|---|---|
| v1.3.1 (임시) | 2026.12.21 | 팀 헬퍼 | 앨범을 확정하면 PDF를 바로 내려받는 방식으로 변경. 24시간 보관, 만료, 완성 알림 삭제 (API-088, 096~099, 076). 자세한 내용은 아래 표 참조 |
| v1.3 (임시) | 2026.12.20 | 팀 헬퍼 | 기획서 v3.0.6 반영. 다이어리·공유 API 삭제, 사진 그룹 확인, 앨범(P1), 진료 기록 직접 입력 추가. 자세한 내용은 아래 표 참조 |
| v1.2 (임시) | 2026.12.20 | 팀 헬퍼 | 앨범 만들기를 중간 발표 시연 범위에 넣어 P0로 변경. 경로와 필드는 그대로 |
| v1.1 (임시) | 2026.12.20 | 팀 헬퍼 | 기획서 v2.9와 4회차 멘토링 내용 반영 |
| v1.0 | 2026.12.18 | 팀 헬퍼 | 최초 작성 |

경로, 필드, 오류 코드를 바꾸면 버전을 올리고 API ID와 바뀐 내용을 적는다. 삭제한 API의 ID는 다시 쓰지 않으므로 번호가 중간에 비어 있다.

### v1.3.1에서 바뀐 것

| 바뀐 내용 | API |
|---|---|
| 앨범 상태 `expired`, 필드 `expires_at`, 오류 `album_expired`(410) 삭제 | API-088, API-096, API-097, API-098 |
| PDF를 내려받으면 파일과 앨범 요청을 지움. 다시 내려받을 수 없음 | API-098 |
| PDF 만들기에 실패하면 같은 앨범으로 다시 확정할 수 있음 | API-097 |
| 끝내지 않은 이전 앨범은 새 앨범을 만들 때 지움. `album_in_progress`는 구성이나 PDF를 만드는 중일 때만 줌 | API-088 |
| 알림 유형 `album_ready`와 기록 종류 `album` 삭제 | API-076 |

백엔드 코드(`album_expired`, `album_ready`, 앨범 테이블)는 아직 v1.3이다. #73과 #123에서 맞춘다.

### v1.3에서 바뀐 것

기획서 v3.0.6은 팀 검토안이다. '잠정'이라고 적힌 값은 확정되면 다시 맞춘다. 요구사항 번호도 v3.0.6 번호로 모두 바꿨다.

| 바뀐 내용 | API |
|---|---|
| 다이어리 삭제 | API-059, API-060, API-061, API-062, API-063, API-064, API-066 삭제 |
| 카카오톡·링크 공유 삭제 | API-065, API-067, API-068, API-069 삭제 |
| 사진을 올리면 먼저 검수하고, 상황이 섞였으면 그룹을 확인한 뒤 저장. 사진 올리기 경로가 `/photo-uploads`로 바뀌고 메시지의 `photo_post_id`가 `photo_upload_id`로 바뀜 | API-032, API-092, API-093, API-094, API-025 |
| 게시물에 글만 있어도 됨. 날짜, 태그, 활동 연결을 사진에서 게시물로 옮김. 경로가 `/feed-posts`로 바뀜 | API-083, API-085, API-086, API-087, API-038, API-039, API-040 |
| 문서를 외부로 보내기 전 동의, 보류되면 직접 입력 | API-052, API-054, API-095 |
| 앨범을 P1로 변경. 제안 → 확인 → PDF 내려받기 (v1.3.1에서 보관 방식 변경) | API-088, API-096, API-097, API-098, API-099 |
| 작업 상태 조회 삭제. 사진, 문서, 앨범이 각자 상태를 알려줌 | API-080 삭제 |
| 입력 오류 상태 코드를 팀 규칙에 맞춰 422에서 400으로 변경 | 입력값을 받는 모든 API |

### 프론트엔드와 백엔드가 꼭 맞춰야 할 것

1. **새 기록은 챗봇 메시지 API로만 만든다.** 활동, 건강 메모, 몸무게, 일정에는 등록 API가 없고 조회·수정·삭제만 있다. 예외는 사진 그룹 확인, 진료 문서 승인, 진료 기록 직접 입력이다.
2. **저장 요청에는 `Idempotency-Key`를 붙이고, 다시 시도할 때는 같은 값을 보낸다.** 새 값을 보내면 기록이 두 번 저장된다.
3. **null은 '미기록'이다.** 화면에서 '없음'이나 0으로 바꿔 보여주지 않는다.
4. **진료 문서와 상황이 섞인 사진은 확인 API를 호출해야 저장된다.** 확인하기 전에는 피드, 건강관리, 통계에 나오지 않는다.
5. **사진은 최대 10장을 한 번에 올린다.** 2장씩 나눠 검수하는 일은 서버가 하므로 화면에서 나눠 보내지 않는다.
6. **다른 회원의 기록은 403이 아니라 404로 응답한다.** 기록이 있다는 사실도 알려주지 않는다.
7. **화면은 `message` 문구가 아니라 `code`로 오류를 구분한다.**
8. **AI 호출이 실패하면 아무것도 저장되지 않는다.** 저장된 것처럼 보여주지 않는다.

---

## 2. 공통 규격

### 2.1 주소와 버전

| 항목 | 내용 |
|---|---|
| API 유형 | REST API, JSON(UTF-8) |
| 개발 환경 | http://localhost:8000 |
| 운영 환경 | https://{서비스 도메인}. 화면과 API를 같은 도메인으로 제공한다 |
| 기본 경로 | `/api/v1`. 상태 확인 API 2개만 예외 |
| 계약 기준 | FastAPI가 만드는 OpenAPI 문서(`/docs`, `/openapi.json`). 구현한 뒤 이 문서와 다르면 안 된다 |
| 버전을 올리는 경우 | 필드 삭제, 이름·타입 변경, 필수 입력 추가처럼 기존 화면이 깨지는 변경 |
| 버전을 유지하는 경우 | API 추가, 선택 입력 추가, 응답 필드 추가 |

### 2.2 주소 규칙

- 리소스 이름은 소문자 복수형 명사를 쓰고 낱말은 하이픈으로 잇는다(`/health-notes`).
- 반려동물에 속한 기록은 `/pets/{pet_id}/` 아래에 둔다. 지금은 1마리지만 P3 다중 반려동물에서도 주소가 바뀌지 않는다.
- 대화와 알림처럼 반려동물 없이 찾을 수 있는 것은 최상위에 둔다.
- 승인처럼 단순 수정이 아닌 일은 명사로 만든 하위 경로에 POST한다(`/approval`).

| Method | 용도 |
|---|---|
| GET | 조회. 데이터를 바꾸지 않는다 |
| POST | 생성, 승인, 처리 요청 |
| PUT | 전체 교체 또는 여러 번 호출해도 결과가 같은 설정 |
| PATCH | 보낸 필드만 수정. 보내지 않은 필드는 그대로, null을 보내면 지움 |
| DELETE | 삭제, 취소, 연결 해제 |

### 2.3 인증

| 항목 | 내용 |
|---|---|
| 방식 | JWT를 httpOnly 쿠키로 전달. 화면의 자바스크립트가 토큰을 읽을 수 없다 |
| 액세스 토큰 | 쿠키 `access_token`, 15분 |
| 리프레시 토큰 | 쿠키 `refresh_token`, 14일. `/api/v1/auth` 경로에만 보내고 쓸 때마다 교체 |
| CSRF 방지 | 로그인 후 GET 이외의 요청에는 쿠키 `csrf_token`의 값을 `X-CSRF-Token` 헤더에도 넣는다. `/auth/refresh`도 포함한다 |
| 만료 처리 | `token_expired`를 받으면 `/auth/refresh`를 1번 호출하고 원래 요청을 다시 보낸다. 실패하면 로그인 화면으로 이동 |
| 쿠키 속성 | HttpOnly(csrf_token 제외), Secure, SameSite=Lax |

```http
POST /api/v1/conversations HTTP/1.1
Cookie: access_token=...; csrf_token=abc123
X-CSRF-Token: abc123
Content-Type: application/json
```

### 2.4 접근 권한

| 권한 | 설명 |
|---|---|
| PUBLIC | 로그인 없이 호출할 수 있다 |
| USER | 로그인한 회원. 자기 정보만 다룬다 |
| OWNER | 로그인한 회원이면서 주소에 있는 반려동물·기록의 주인이어야 한다. 아니면 404 |

관리자 권한은 없다. 로그인하지 않은 사람에게 기록을 공개하는 API도 없다(기획서 2.2). 지식 자료는 팀의 적재 스크립트로만 등록한다. 가족 공동 관리 권한은 P2이다.

### 2.5 요청 헤더

| 헤더 | 필수 | 설명 |
|---|---|---|
| Content-Type | 본문이 있을 때 | `application/json`. 파일을 올릴 때만 `multipart/form-data` |
| X-CSRF-Token | 로그인 후 GET 이외 | 2.3절 참조 |
| Idempotency-Key | 3장에 '중복 방지'로 표시한 API | 요청마다 새로 만든 UUID. 다시 시도할 때는 같은 값 |
| X-Request-ID | N | 요청 추적 값. 없으면 서버가 만들어 응답 헤더로 돌려준다 |

**중복 방지 규칙**

- 같은 키와 같은 내용이면 다시 저장하지 않고 처음 응답을 그대로 준다. 키는 24시간 보관한다.
- 같은 키로 다른 내용을 보내면 `idempotency_key_reused`, 처음 요청을 처리하는 중이면 `request_in_progress`를 준다.
- 실패한 요청의 키는 보관하지 않으므로 같은 키로 다시 시도할 수 있다.

### 2.6 성공 응답

한 건은 객체를 그대로 준다. 목록은 모두 아래 모양으로 준다. 공통 감싸기(`data`)는 쓰지 않는다. FastAPI의 응답 모델과 OpenAPI 문서가 그대로 일치하도록 하기 위해서이다.

```json
{
  "items": [
    {
      "id": "0193a1b2-0051-7000-8000-000000000051",
      "title": "공원 산책"
    }
  ],
  "next_cursor": "eyJpZCI6..."
}
```

- 결과가 없으면 `items`는 빈 배열이다. 오류가 아니다.
- `next_cursor`가 null이면 마지막 페이지이다. 값이 있으면 그대로 `cursor`에 넣어 다음 페이지를 받는다.
- `limit`은 1~100이며 기본 20이다. 페이지 번호를 쓰지 않으므로 중간에 새 기록이 생겨도 같은 항목이 두 번 나오지 않는다.
- 정렬 순서는 API마다 고정한다.

### 2.7 데이터 표현

| 항목 | 규칙 | 예 |
|---|---|---|
| 필드명 | snake_case | `occurred_on` |
| ID | UUID 문자열 | `0193a1b2-0051-7000-8000-000000000051` |
| 일시 | ISO 8601, UTC. 화면에서 한국 시각으로 바꾼다 | `2026-12-18T01:00:00Z` |
| 날짜 | YYYY-MM-DD. 한국 시각 기준의 날짜 | `2026-12-18` |
| 일정·활동 시각 | HH:MM, 한국 시각 | `20:00` |
| 몸무게 | kg 단위 숫자, 소수 2자리까지 | `4.2` |
| 상태·유형 | 영문 소문자 값. 한글 문구는 화면에서 붙인다 | `walk` |
| 값이 없음 | 필드를 빼지 않고 null로 준다. 목록은 빈 배열 | `null`, `[]` |

### 2.8 오류 응답

```json
{
  "error": {
    "code": "validation_error",
    "message": "입력한 내용을 확인해 주세요.",
    "details": [
      {
        "field": "name",
        "reason": "이름을 입력해 주세요."
      }
    ],
    "request_id": "req_01J..."
  }
}
```

| 필드명 | 타입 | null | 설명 |
|---|---|---|---|
| code | string | N | 오류 코드. 화면은 이 값으로 처리를 나눈다 |
| message | string | N | 사용자에게 보여줄 수 있는 한국어 문구 |
| details | array | N | 입력 필드별 오류. 없으면 빈 배열 |
| request_id | string | N | 오류 추적 값. 문의나 로그 확인에 쓴다 |

- FastAPI의 기본 검증 오류와 `HTTPException`도 같은 모양으로 바꿔 준다.
- 스택 트레이스, SQL, AI 프롬프트, 진료 내용은 오류 응답에 넣지 않는다.

### 2.9 HTTP 상태 코드

| 코드 | 사용하는 경우 |
|---|---|
| 200 | 조회, 수정, 처리 성공 |
| 201 | 새로 만들어짐 |
| 202 | 요청을 받았고 백그라운드로 처리 중 |
| 204 | 성공했고 돌려줄 본문이 없음 |
| 302 | 소셜 로그인 화면 이동 |
| 400 | 입력값이 규칙에 맞지 않음. FastAPI 기본값 422를 400으로 바꿔 준다 |
| 401 | 로그인이 필요하거나 만료됨 |
| 403 | CSRF 확인 실패 |
| 404 | 없거나 내 것이 아님 |
| 409 | 현재 상태와 맞지 않음(중복, 이미 처리됨) |
| 413 | 파일이 너무 큼 |
| 415 | 지원하지 않는 파일 형식 |
| 429 | 요청이 너무 많음 |
| 500 | 서버 오류 |
| 503 | AI 서비스를 쓸 수 없음 |
| 504 | AI 응답 시간 초과 |

### 2.10 오류 코드

| 오류 코드 | 상태 코드 | 뜻 | 프론트엔드 처리 |
|---|---|---|---|
| `validation_error` | 400 | 입력값 형식·길이·필수값 오류 | `details`의 필드 옆에 안내 표시 |
| `consent_required` | 400 | 외부 AI 전송에 동의하지 않음 | 전송 범위를 보여주고 동의 또는 직접 입력을 고르게 함 |
| `unauthorized` | 401 | 로그인하지 않음 또는 토큰이 유효하지 않음 | 로그인 화면으로 이동 |
| `token_expired` | 401 | 액세스 토큰 만료 | `/auth/refresh`를 1번 호출한 뒤 재요청 |
| `reauthentication_required` | 401 | 소셜 본인 확인이 필요하거나 5분이 지남 | 본인 확인 단계로 이동 |
| `csrf_failed` | 403 | CSRF 토큰이 없거나 다름 | 새로고침 후 다시 시도 안내 |
| `not_found` | 404 | 대상이 없거나 다른 회원의 기록임 | 찾을 수 없다는 안내 |
| `pet_already_registered` | 409 | 반려동물을 이미 등록한 적이 있음 | 1마리만 등록할 수 있다고 안내 |
| `pet_required` | 409 | 반려동물을 아직 등록하지 않음 | 등록 화면으로 이동 |
| `idempotency_key_reused` | 409 | 같은 키로 다른 내용을 보냄 | 새 키를 만들어 다시 요청 |
| `request_in_progress` | 409 | 같은 요청을 처리하는 중 | 잠시 뒤 같은 키로 재요청 |
| `action_expired` | 409 | 이미 답했거나 지나간 카드의 버튼 | 대화를 새로고침 |
| `activity_date_choice_required` | 409 | 연결된 활동의 날짜도 바꿀지 정해야 함 | '활동 날짜도 변경 / 게시물만 변경' 확인 창 |
| `duplicate_visit` | 409 | 같은 날·같은 병원 진료 기록이 있음 | 중복 확인 체크 후 저장 |
| `same_visit_choice_required` | 409 | 같은 방문으로 보이는 병원 활동이 있는데 선택하지 않음 | '같은 방문이에요 / 다른 방문이에요' 선택 요청 |
| `activity_delete_choice_required` | 409 | 연결된 활동도 지울지 정해야 함 | '활동도 삭제 / 활동은 유지' 확인 창 |
| `invalid_status` | 409 | 현재 상태에서 할 수 없는 작업 | 최신 상태를 다시 조회 |
| `album_in_progress` | 409 | 이미 만들고 있는 앨범이 있음 | 잠시 뒤 다시 시도하도록 안내 |
| `weight_date_conflict` | 409 | 옮기려는 날짜에 다른 몸무게 기록이 있음 | 그 날짜의 기록을 먼저 고치거나 지우도록 안내 |
| `age_birth_mismatch` | 400 | 입력한 나이와 생년월일이 맞지 않음 | 계산한 나이를 안내 |
| `invalid_token` | 400 | 확인 링크가 만료됐거나 이미 사용됨 | 확인 메일 다시 보내기 안내 |
| `no_health_records` | 400 | 고른 기간에 건강기록이 없음 | PDF 버튼을 막고 안내 |
| `no_photos` | 400 | 고른 조건에 앨범으로 만들 사진이 없음 | 사진이나 기간을 다시 고르도록 안내 |
| `file_too_large` | 413 | 파일 크기 초과 | 용량 제한 안내 |
| `unsupported_file_type` | 415 | 지원하지 않는 파일 형식 | 지원 형식 안내 |
| `too_many_requests` | 429 | 짧은 시간에 너무 많이 요청함 | `Retry-After` 헤더의 시간 뒤 재시도 안내 |
| `internal_error` | 500 | 예상하지 못한 서버 오류 | 잠시 뒤 재시도 안내 |
| `ai_unavailable` | 503 | AI 서비스 장애 또는 비용 한도 도달 | 저장되지 않았음을 알리고 다시 시도 버튼 표시 |
| `ai_timeout` | 504 | AI 응답 시간 초과 | 저장되지 않았음을 알리고 다시 시도 버튼 표시 |

**3장과 5장에 따로 적지 않는 공통 오류**

| 조건 | 오류 코드 |
|---|---|
| 모든 API | `internal_error` |
| 권한이 USER·OWNER | `unauthorized`, `token_expired` |
| 권한이 USER·OWNER이고 GET이 아님 | `csrf_failed` |
| 권한이 OWNER | `not_found` |
| 입력값이 있음 | `validation_error` |
| 중복 방지 대상 | `idempotency_key_reused`, `request_in_progress` |

### 2.11 제한과 보안

| 항목 | 내용 |
|---|---|
| CORS | 화면과 API가 같은 도메인이므로 다른 출처를 허용하지 않는다. 개발 환경은 Next.js가 `/api` 요청을 백엔드로 넘긴다 |
| 파일 | 사진·진료 문서 장당 10MB, 사진 한 번에 10장, 음성 10MB·30초 |
| 요청 제한 | 확인 메일 1시간에 5통, 메시지 1분에 20건 |
| 처리 시간 | 메시지 보내기는 최대 30초. 더 걸리는 사진 검수, 진료 문서, 앨범은 202로 받고 상태를 조회한다 |
| 로그 | 요청 ID, 경로, 상태 코드, 처리 시간만 남긴다. 본문, 이메일, 토큰, 진료 내용은 남기지 않는다 |

---

## 3. API 목록

총 81개이다(P0 69개, P1 12개). 경로 앞의 `/api/v1`은 생략했다.

### 3.1 계정·인증

| API ID | API명 | Method | 경로 | 권한 | 우선순위 | 중복 방지 | 화면 | 요구사항 |
|---|---|---|---|---|---|---|---|---|
| API-003 | 로그인 연장 | POST | `/auth/refresh` | PUBLIC | P0 |  | 공통 | FR-002 |
| API-004 | 로그아웃 | POST | `/auth/logout` | USER | P0 |  | 공통, SCR-13 | FR-002 |
| API-005 | 소셜 인증 시작 | GET | `/auth/oauth/{provider}/start` | PUBLIC | P0 |  | SCR-01, SCR-13 | FR-001, FR-002, FR-005, FR-006, FR-009(P1) |
| API-006 | 소셜 인증 결과 처리 | GET | `/auth/oauth/{provider}/callback` | PUBLIC | P0 |  | SCR-01, SCR-13 | FR-001, FR-002, FR-005, FR-006, NFR-006 |
| API-007 | 내 계정 조회 | GET | `/me` | USER | P0 |  | 공통, SCR-13 | FR-003, FR-008 |
| API-011 | 알림 설정 조회 | GET | `/me/notification-settings` | USER | P0 |  | SCR-12, SCR-13 | FR-007, FR-070 |
| API-012 | 알림용 이메일 등록·변경 | PUT | `/me/notification-settings/email` | USER | P0 |  | SCR-13 | FR-007, NFR-025 |
| API-013 | 알림 설정 변경 | PATCH | `/me/notification-settings` | USER | P0 |  | SCR-12, SCR-13 | FR-007, FR-070 |
| API-014 | 알림용 이메일 수신 확인 | POST | `/notification-email-verifications` | PUBLIC | P0 |  | 메일 링크 | FR-007, NFR-025 |
| API-015 | 회원 탈퇴 | POST | `/me/withdrawal` | USER | P1 |  | SCR-13 | FR-009(P1), NFR-003, NFR-010 |

### 3.2 반려동물·홈

| API ID | API명 | Method | 경로 | 권한 | 우선순위 | 중복 방지 | 화면 | 요구사항 |
|---|---|---|---|---|---|---|---|---|
| API-016 | 반려동물 조회 | GET | `/pets` | USER | P0 |  | SCR-10, SCR-13 | FR-004, FR-010 |
| API-017 | 반려동물 등록 | POST | `/pets` | USER | P0 | O | SCR-10 | FR-004, FR-010, NFR-015 |
| API-018 | 반려동물 수정 | PATCH | `/pets/{pet_id}` | OWNER | P0 |  | SCR-10 | FR-010 |
| API-019 | 홈 요약 조회 | GET | `/pets/{pet_id}/home` | OWNER | P0 |  | SCR-02 | FR-017 |

### 3.3 챗봇

| API ID | API명 | Method | 경로 | 권한 | 우선순위 | 중복 방지 | 화면 | 요구사항 |
|---|---|---|---|---|---|---|---|---|
| API-020 | 대화 시작 | POST | `/conversations` | USER | P0 |  | SCR-03 | FR-018, FR-026(P1) |
| API-021 | 대화 목록 조회 | GET | `/conversations` | USER | P1 |  | SCR-03 | FR-025(P1) |
| API-022 | 대화 상세 조회 | GET | `/conversations/{conversation_id}` | OWNER | P1 |  | SCR-03 | FR-025(P1), FR-027(P1) |
| API-023 | 대화 삭제 | DELETE | `/conversations/{conversation_id}` | OWNER | P1 |  | SCR-03 | FR-026(P1), NFR-005 |
| API-024 | 메시지 조회 | GET | `/conversations/{conversation_id}/messages` | OWNER | P0 |  | SCR-03 | FR-045, FR-025(P1) |
| API-025 | 메시지 보내기 | POST | `/conversations/{conversation_id}/messages` | OWNER | P0 | O | SCR-03 | FR-019, FR-020, FR-024, FR-028, FR-042~045, FR-047, FR-065, FR-066, FR-073~075, FR-027(P1), NFR-013, NFR-017, NFR-019, NFR-023 |
| API-026 | 카드 버튼 응답 | POST | `/conversations/{conversation_id}/actions` | OWNER | P0 | O | SCR-03 | FR-020, FR-024, FR-047, NFR-017 |
| API-027 | 음성 전사 | POST | `/pets/{pet_id}/voice-transcriptions` | OWNER | P0 |  | SCR-03 | FR-022, NFR-005 |

### 3.4 활동

| API ID | API명 | Method | 경로 | 권한 | 우선순위 | 중복 방지 | 화면 | 요구사항 |
|---|---|---|---|---|---|---|---|---|
| API-028 | 활동 목록 조회 | GET | `/pets/{pet_id}/activities` | OWNER | P0 |  | SCR-04, SCR-08 | FR-042, FR-064, FR-067, FR-040(P1) |
| API-029 | 활동 상세 조회 | GET | `/pets/{pet_id}/activities/{activity_id}` | OWNER | P0 |  | SCR-04, SCR-08 | FR-045, FR-046, FR-064 |
| API-030 | 활동 수정 | PATCH | `/pets/{pet_id}/activities/{activity_id}` | OWNER | P0 |  | SCR-03, SCR-08 | FR-042, FR-044, FR-068, NFR-012 |
| API-031 | 활동 삭제 | DELETE | `/pets/{pet_id}/activities/{activity_id}` | OWNER | P0 |  | SCR-03, SCR-08 | FR-042 |

### 3.5 통합 피드·사진

| API ID | API명 | Method | 경로 | 권한 | 우선순위 | 중복 방지 | 화면 | 요구사항 |
|---|---|---|---|---|---|---|---|---|
| API-032 | 사진 올리기 | POST | `/pets/{pet_id}/photo-uploads` | OWNER | P0 | O | SCR-03 | FR-028, FR-030, FR-032, FR-035, FR-039(P1), NFR-009, NFR-026, NFR-044 |
| API-092 | 사진 업로드 조회 | GET | `/pets/{pet_id}/photo-uploads/{upload_id}` | OWNER | P0 |  | SCR-03 | FR-030, FR-035, FR-036, NFR-026 |
| API-093 | 사진 그룹 확인 | POST | `/pets/{pet_id}/photo-uploads/{upload_id}/confirmation` | OWNER | P0 | O | SCR-03 | FR-020, FR-024, FR-030, FR-036, FR-043, FR-046, NFR-003, NFR-016, NFR-017 |
| API-094 | 사진 업로드 취소 | DELETE | `/pets/{pet_id}/photo-uploads/{upload_id}` | OWNER | P0 |  | SCR-03 | FR-024, FR-034 |
| API-083 | 통합 피드 조회 | GET | `/pets/{pet_id}/feed` | OWNER | P0 |  | SCR-04 | FR-031, FR-037, FR-038 |
| API-084 | 피드 월별 개수 조회 | GET | `/pets/{pet_id}/feed/months` | OWNER | P0 |  | SCR-04 | FR-038 |
| API-085 | 피드 게시물 조회 | GET | `/pets/{pet_id}/feed-posts/{post_id}` | OWNER | P0 |  | SCR-03, SCR-04 | FR-031, FR-045 |
| API-086 | 피드 게시물 수정 | PATCH | `/pets/{pet_id}/feed-posts/{post_id}` | OWNER | P0 |  | SCR-04 | FR-029, FR-032, FR-033 |
| API-087 | 피드 게시물 삭제 | DELETE | `/pets/{pet_id}/feed-posts/{post_id}` | OWNER | P0 |  | SCR-04 | FR-034, NFR-012 |
| API-033 | 사진 목록 조회 | GET | `/pets/{pet_id}/photos` | OWNER | P0 |  | SCR-04 | FR-031 |
| API-034 | 사진 상세 조회 | GET | `/pets/{pet_id}/photos/{photo_id}` | OWNER | P0 |  | SCR-04 | FR-031, FR-032 |
| API-035 | 사진 파일 조회 | GET | `/pets/{pet_id}/photos/{photo_id}/image` | OWNER | P0 |  | SCR-02~04 | FR-031, FR-037, NFR-004 |
| API-036 | 사진 정보 수정 | PATCH | `/pets/{pet_id}/photos/{photo_id}` | OWNER | P0 |  | SCR-04 | FR-029, FR-032 |
| API-037 | 사진 삭제 | DELETE | `/pets/{pet_id}/photos/{photo_id}` | OWNER | P0 |  | SCR-04 | FR-034, NFR-012 |
| API-038 | 게시물에 활동 연결 | PUT | `/pets/{pet_id}/feed-posts/{post_id}/activity` | OWNER | P1 |  | SCR-04 | FR-040(P1) |
| API-039 | 게시물의 활동 연결 해제 | DELETE | `/pets/{pet_id}/feed-posts/{post_id}/activity` | OWNER | P1 |  | SCR-04 | FR-040(P1) |
| API-040 | 피드 자연어 검색 | POST | `/pets/{pet_id}/feed-searches` | OWNER | P1 |  | SCR-04 | FR-041(P1) |

### 3.6 건강관리

| API ID | API명 | Method | 경로 | 권한 | 우선순위 | 중복 방지 | 화면 | 요구사항 |
|---|---|---|---|---|---|---|---|---|
| API-041 | 건강 프로필 조회 | GET | `/pets/{pet_id}/health-profile` | OWNER | P0 |  | SCR-07 | FR-049 |
| API-042 | 건강 프로필 저장 | PUT | `/pets/{pet_id}/health-profile` | OWNER | P0 |  | SCR-07 | FR-049, NFR-018 |
| API-043 | 몸무게 조회 | GET | `/pets/{pet_id}/weights` | OWNER | P0 |  | SCR-07 | FR-050, FR-051 |
| API-044 | 몸무게 수정 | PATCH | `/pets/{pet_id}/weights/{weight_id}` | OWNER | P0 |  | SCR-03, SCR-07 | FR-050 |
| API-045 | 몸무게 삭제 | DELETE | `/pets/{pet_id}/weights/{weight_id}` | OWNER | P0 |  | SCR-03, SCR-07 | FR-050 |
| API-046 | 건강 메모 조회 | GET | `/pets/{pet_id}/health-notes` | OWNER | P0 |  | SCR-07 | FR-053 |
| API-047 | 건강 메모 수정 | PATCH | `/pets/{pet_id}/health-notes/{health_note_id}` | OWNER | P0 |  | SCR-03, SCR-07 | FR-053 |
| API-048 | 건강 메모 삭제 | DELETE | `/pets/{pet_id}/health-notes/{health_note_id}` | OWNER | P0 |  | SCR-03, SCR-07 | FR-053 |
| API-049 | 진료 기록 조회 | GET | `/pets/{pet_id}/medical-visits` | OWNER | P0 |  | SCR-07 | FR-052, FR-057 |
| API-050 | 진료 기록 수정 | PATCH | `/pets/{pet_id}/medical-visits/{medical_visit_id}` | OWNER | P0 |  | SCR-07 | FR-052, NFR-014 |
| API-051 | 진료 기록 삭제 | DELETE | `/pets/{pet_id}/medical-visits/{medical_visit_id}` | OWNER | P0 |  | SCR-07 | FR-052, FR-057 |
| API-052 | 진료 문서 올리기 | POST | `/pets/{pet_id}/medical-documents` | OWNER | P0 | O | SCR-03 | FR-021, FR-023, FR-048, FR-055, NFR-007, NFR-008 |
| API-053 | 진료 문서 처리 조회 | GET | `/pets/{pet_id}/medical-documents/{document_id}` | OWNER | P0 |  | SCR-03 | FR-021, FR-048, FR-054 |
| API-054 | 개인정보 확인 후 계속 | POST | `/pets/{pet_id}/medical-documents/{document_id}/masking-confirmation` | OWNER | P0 |  | SCR-03 | FR-048, NFR-007, NFR-008 |
| API-055 | 진료 문서 승인 | POST | `/pets/{pet_id}/medical-documents/{document_id}/approval` | OWNER | P0 | O | SCR-03 | FR-052, FR-054, FR-055, NFR-003, NFR-017, FR-057 |
| API-056 | 진료 문서 취소 | DELETE | `/pets/{pet_id}/medical-documents/{document_id}` | OWNER | P0 |  | SCR-03 | FR-021, FR-023, NFR-007 |
| API-095 | 진료 기록 직접 입력 | POST | `/pets/{pet_id}/medical-visits` | OWNER | P0 | O | SCR-03, SCR-07 | FR-048, FR-052, FR-054, FR-057, NFR-007, NFR-014 |
| API-057 | 건강기록 PDF 만들기 | GET | `/pets/{pet_id}/health-report` | OWNER | P0 |  | SCR-07 | FR-056, NFR-018 |

### 3.7 일정·통계

| API ID | API명 | Method | 경로 | 권한 | 우선순위 | 중복 방지 | 화면 | 요구사항 |
|---|---|---|---|---|---|---|---|---|
| API-070 | 월 캘린더 조회 | GET | `/pets/{pet_id}/calendar` | OWNER | P0 |  | SCR-08 | FR-064, FR-065, FR-068 |
| API-089 | 일정 목록 조회 | GET | `/pets/{pet_id}/schedules` | OWNER | P0 |  | SCR-08 | FR-065, FR-066 |
| API-071 | 일정 회차 수정 | PATCH | `/pets/{pet_id}/occurrences/{occurrence_id}` | OWNER | P0 |  | SCR-08 | FR-065~067 |
| API-072 | 일정 회차 삭제 | DELETE | `/pets/{pet_id}/occurrences/{occurrence_id}` | OWNER | P0 |  | SCR-08 | FR-065, FR-066 |
| API-073 | 일정 전체 수정 | PATCH | `/pets/{pet_id}/schedules/{schedule_id}` | OWNER | P0 |  | SCR-03, SCR-08 | FR-065, FR-066 |
| API-074 | 일정 전체 삭제 | DELETE | `/pets/{pet_id}/schedules/{schedule_id}` | OWNER | P0 |  | SCR-03, SCR-08 | FR-065, NFR-025 |
| API-075 | 활동 통계 조회 | GET | `/pets/{pet_id}/stats` | OWNER | P0 |  | SCR-09 | FR-069, FR-057 |

### 3.8 알림

| API ID | API명 | Method | 경로 | 권한 | 우선순위 | 중복 방지 | 화면 | 요구사항 |
|---|---|---|---|---|---|---|---|---|
| API-076 | 받은 알림 조회 | GET | `/notifications` | USER | P0 |  | SCR-12 | FR-070, FR-071, FR-072(P1) |
| API-077 | 읽지 않은 알림 수 조회 | GET | `/notifications/unread-count` | USER | P0 |  | 공통 | FR-071, FR-077 |
| API-078 | 알림 읽음 처리 | PUT | `/notifications/{notification_id}/read` | OWNER | P0 |  | SCR-12 | FR-071 |
| API-079 | 모든 알림 읽음 처리 | PUT | `/notifications/read` | USER | P0 |  | SCR-12 | FR-071 |
| API-090 | 알림 삭제 | DELETE | `/notifications/{notification_id}` | OWNER | P0 |  | SCR-12 | FR-071 |
| API-091 | 모든 알림 삭제 | DELETE | `/notifications` | USER | P0 |  | SCR-12 | FR-071 |

### 3.9 앨범(P1)

| API ID | API명 | Method | 경로 | 권한 | 우선순위 | 중복 방지 | 화면 | 요구사항 |
|---|---|---|---|---|---|---|---|---|
| API-088 | 앨범 만들기 | POST | `/pets/{pet_id}/albums` | OWNER | P1 | O | SCR-05 | FR-058, FR-059, FR-063 |
| API-096 | 앨범 조회 | GET | `/pets/{pet_id}/albums/{album_id}` | OWNER | P1 |  | SCR-06 | FR-060, FR-062, FR-063 |
| API-097 | 앨범 확정 | POST | `/pets/{pet_id}/albums/{album_id}/approval` | OWNER | P1 | O | SCR-06 | FR-060~062, NFR-003 |
| API-098 | 앨범 내려받기 | GET | `/pets/{pet_id}/albums/{album_id}/file` | OWNER | P1 |  | SCR-06 | FR-060, FR-061, FR-063, NFR-004 |
| API-099 | 앨범 취소 | DELETE | `/pets/{pet_id}/albums/{album_id}` | OWNER | P1 |  | SCR-05, SCR-06 | FR-063 |

### 3.10 공통 작업

| API ID | API명 | Method | 경로 | 권한 | 우선순위 | 중복 방지 | 화면 | 요구사항 |
|---|---|---|---|---|---|---|---|---|
| API-081 | 서비스 상태 확인 | GET | `/health` | PUBLIC | P0 |  | 운영 | NFR-032 |
| API-082 | 서비스 준비 상태 확인 | GET | `/health/ready` | PUBLIC | P0 |  | 운영 | NFR-032 |

### 3.11 API를 따로 만들지 않은 기능

| 기능 | 이유 |
|---|---|
| 활동·건강 메모·몸무게·일정 등록 | 챗봇 메시지로만 받는다 |
| 위험 음식·질병 질문 | 챗봇 메시지로 처리한다(FR-073~075) |
| 이메일·비밀번호 로그인, 로그인 수단 연결, 계정 병합 | 제공하지 않는 기능이다(기획서 2.2) |
| 다이어리, 외부 공유 | 제공하지 않는 기능이다(기획서 2.2) |
| 알림 시각 설정 | 오전 6시로 고정이다(FR-065) |
| 앨범 목록 | 영구 보관을 하지 않는다(FR-060) |
| 외부 캘린더 연동, 텔레그램 알림 | 팀 승인 전이라 구현 범위가 아니다(기획서 13절) |
| 사이드바(FR-078) | 화면 동작이라 서버가 필요 없다 |
| 지식 자료 등록 | 관리자 화면이 없어 적재 스크립트로 처리한다 |

---

## 4. 주요 호출 흐름

### 4.1 사진과 글로 기록하기

```mermaid
sequenceDiagram
    actor U as 보호자
    participant F as 화면
    participant B as API 서버
    participant L as AI
    U->>F: 사진과 글을 쓰고 보내기
    F->>B: API-032 사진 올리기
    B-->>F: 202 업로드 ID
    F->>B: API-025 메시지 보내기 (글, 업로드 ID)
    B->>L: 글에서 의도와 사실 추출
    B-->>F: photo_review 카드
    par 백그라운드 검수
        B->>L: 2장씩 검수 (최대 5번)
        L-->>B: 사진별 짧은 요약
        B->>B: 요약만 비교해 그룹 제안
    end
    loop 2초마다
        F->>B: API-092 업로드 조회
    end
    alt 상황이 하나로 분명함
        B->>B: 게시물과 활동 저장
        B-->>F: completed, saved 카드
    else 상황이 섞였거나 불확실함
        B-->>F: awaiting_confirmation, 그룹 미리보기
        U->>F: 나누기, 합치기, 글 고치기
        F->>B: API-093 그룹 확인
        B-->>F: 저장된 게시물
    end
    opt 빠진 내용이 있음
        B-->>F: follow_up 카드
        F->>B: API-025 답변 보내기
        B-->>F: 같은 활동을 보충한 saved 카드
    end
```

사진이 없으면 업로드 단계 없이 메시지 응답에서 바로 저장 결과를 받는다. AI가 실패하면 503 또는 504를 주고 아무것도 저장하지 않으며, 같은 `Idempotency-Key`로 다시 보낸다.

### 4.2 진료 문서 저장하기

```mermaid
sequenceDiagram
    actor U as 보호자
    participant F as 화면
    participant B as API 서버
    participant W as 백그라운드 작업
    U->>F: 미리보기에서 자르기, 가리기, 전송 동의
    F->>B: API-052 진료 문서 올리기
    B-->>F: 202 처리 ID
    B->>W: 개인정보 찾아 가리고 남은 위험 검사
    loop 2초마다
        F->>B: API-053 처리 조회
    end
    alt needs_confirmation (개인정보가 남아 전송 보류)
        U->>F: 더 가리거나 다시 찍기
        F->>B: API-054 개인정보 확인 후 계속
    else 가리기 어려움
        F->>B: API-095 직접 입력해 저장하고 끝내기
    end
    W->>W: 가린 이미지를 외부 AI로 보내 항목 추출, 이미지 폐기
    B-->>F: review 상태와 초안
    U->>F: 확인하고 고치기
    opt 같은 날 병원 활동이 있음
        U->>F: 같은 방문 또는 다른 방문 고르기
    end
    F->>B: API-055 승인
    B-->>F: 진료 기록 (같은 방문이면 횟수 그대로, 아니면 1회 추가)
```

### 4.3 앨범 만들기 (P1)

```mermaid
sequenceDiagram
    actor U as 보호자
    participant F as 화면
    participant B as API 서버
    participant W as 백그라운드 작업
    U->>F: 피드에서 앨범 만들기, 기간과 주제 고르기
    F->>B: API-088 앨범 만들기
    B-->>F: 202 앨범 ID
    B->>W: 저장된 게시물과 활동으로 쪽 구성 제안
    loop 2초마다
        F->>B: API-096 앨범 조회
    end
    B-->>F: review, 쪽 구성
    U->>F: 사진 순서와 문구 고치기
    F->>B: API-097 확정
    B->>W: PDF 만들기
    loop 2초마다
        F->>B: API-096 앨범 조회
    end
    B-->>F: completed
    F->>B: API-098 PDF 내려받기
    B-->>F: PDF 파일
    B->>W: 파일과 앨범 요청 삭제
```

### 4.4 소셜 로그인

```mermaid
sequenceDiagram
    participant F as 화면
    participant B as API 서버
    participant P as 카카오·구글
    F->>B: API-005 인증 시작
    B-->>P: 인증 화면으로 이동
    P-->>B: API-006 인증 결과
    alt 가입한 소셜 계정
        B-->>F: logged_in
    else 처음 보는 소셜 계정 (이메일이 같아도 새 회원)
        B-->>F: signed_up
        F->>B: API-017 반려동물 등록
    else 취소 또는 오류
        B-->>F: cancelled, provider_error (계정을 만들지 않음)
    end
```

### 4.5 핵심 시나리오와 필요한 API

기획서 1.4절의 핵심 시나리오 2개이다. 중간 발표에는 이 가운데 1개 이상을 시연하므로 아래 API를 먼저 구현한다. 두 시나리오 모두 로그인과 반려동물 등록을 마친 상태에서 시작한다.

| 시나리오 | 시연 순서 | API |
|---|---|---|
| 통합 피드 | 서로 다른 상황의 사진과 글 보내기 → 그룹 미리보기 확인 → 저장 | API-020, API-032, API-025, API-092, API-093 |
| 통합 피드 | 피드에서 좌우로 넘겨 보기 → 글과 날짜 고치기 | API-083, API-035, API-086 |
| 통합 피드 | 게시물을 나눴어도 산책 횟수는 1회인지 확인 | API-075 |
| 건강관리 | 몸무게와 증상 말하기 → 건강관리 화면에서 확인 | API-025, API-043, API-046 |
| 건강관리 | 진단서 가리기·동의 → 초안 확인·승인 | API-052, API-053, API-055 |
| 건강관리 | 전송이 보류되면 직접 입력 | API-054, API-095 |
| 건강관리 | 진료 이력과 병원 방문 횟수 확인 | API-049, API-075 |

---

## 5. API 상세 명세

- 경로는 `/api/v1`을 포함한 전체 주소로 적었다.
- 오류 표에는 그 API만의 오류를 적었다. 2.10절의 공통 오류는 생략했다.
- 응답 필드의 자세한 설명은 6장에 있다. 같은 응답을 쓰는 API는 예시를 처음 한 번만 적었다.

### 5.1 계정·인증

#### 5.1.1 로그인 연장 (API-003)

리프레시 쿠키로 액세스 토큰을 다시 발급한다.

| 항목 | 내용 |
|---|---|
| 요청 | `POST /api/v1/auth/refresh` |
| 권한 · 우선순위 | PUBLIC · P0 |
| 요구사항 | FR-002 |
| 사용 화면 | 공통 |

**응답**: `204` 본문 없음

**이 API의 오류**

| 상태 코드 | 오류 코드 | 발생 조건 |
|---|---|---|
| 401 | `unauthorized` | 로그인하지 않음 또는 토큰이 유효하지 않음 |
| 403 | `csrf_failed` | CSRF 토큰이 없거나 다름 |

**처리 규칙**

- 호출할 때마다 리프레시 토큰도 새로 바꾼다. 이미 바뀐 토큰이 다시 들어오면 그 로그인 세션을 폐기한다.
- 실패하면 프론트엔드는 다시 시도하지 않고 로그인 화면으로 보낸다.

#### 5.1.2 로그아웃 (API-004)

현재 기기의 로그인을 끝낸다.

| 항목 | 내용 |
|---|---|
| 요청 | `POST /api/v1/auth/logout` |
| 권한 · 우선순위 | USER · P0 |
| 요구사항 | FR-002 |
| 사용 화면 | 공통, SCR-13 |

**응답**: `204` 본문 없음

**처리 규칙**

- 서버의 로그인 세션을 폐기하고 쿠키를 지운다.

#### 5.1.3 소셜 인증 시작 (API-005)

카카오·구글 인증 화면으로 보낸다. 가입과 로그인은 이 방법만 제공한다.

| 항목 | 내용 |
|---|---|
| 요청 | `GET /api/v1/auth/oauth/{provider}/start` |
| 권한 · 우선순위 | PUBLIC · P0 |
| 요구사항 | FR-001, FR-002, FR-005, FR-006, FR-009(P1) |
| 사용 화면 | SCR-01, SCR-13 |

**경로 변수**: `provider` (kakao 또는 google)

**Query Parameter**

| 이름 | 타입 | 필수 | 제약 조건 | 설명 |
|---|---|---|---|---|
| `mode` | string | N | 기본 login | login(가입·로그인), reauth(탈퇴 전 본인 확인). 값: `login`, `reauth` |

**응답**: `302` 본문 없음. `Location` 헤더의 주소로 이동한다.

**이 API의 오류**

| 상태 코드 | 오류 코드 | 발생 조건 |
|---|---|---|
| 401 | `unauthorized` | 로그인하지 않음 또는 토큰이 유효하지 않음 |

**처리 규칙**

- `provider`는 kakao 또는 google이다. reauth는 로그인한 상태에서 가입한 제공자로만 쓸 수 있다.
- 위조 요청을 막는 state 값은 10분짜리 httpOnly 쿠키로 확인한다.
- fetch가 아니라 브라우저 화면 이동으로 호출한다.

#### 5.1.4 소셜 인증 결과 처리 (API-006)

제공자가 돌려준 인증 결과를 처리하고 크럼비 화면으로 보낸다.

| 항목 | 내용 |
|---|---|
| 요청 | `GET /api/v1/auth/oauth/{provider}/callback` |
| 권한 · 우선순위 | PUBLIC · P0 |
| 요구사항 | FR-001, FR-002, FR-005, FR-006, NFR-006 |
| 사용 화면 | SCR-01, SCR-13 |

**경로 변수**: `provider` (kakao 또는 google)

**Query Parameter**

| 이름 | 타입 | 필수 | 제약 조건 | 설명 |
|---|---|---|---|---|
| `code` | string | N | 성공 시 제공자가 전달 | 인증 코드 |
| `state` | string | Y | 시작할 때 만든 값 | 위조 확인 값 |
| `error` | string | N | 취소·실패 시 제공자가 전달 | 오류 |

**응답**: `302` 본문 없음. `Location` 헤더의 주소로 이동한다.

**처리 규칙**

- 프론트엔드가 직접 호출하지 않는다. 결과는 이동할 화면 주소의 `result` 값으로 알려준다.
- `signed_up`: 처음 보는 소셜 계정이라 새로 가입함. 이메일을 받지 못해도 가입된다. / `logged_in`: 이미 가입한 계정으로 로그인함.
- `reauthenticated`: 본인 확인 완료(5분 유효). / `cancelled`: 사용자가 취소함. / `provider_error`: 제공자 장애나 잘못된 인증 결과. 취소와 오류에서는 계정과 세션을 만들지 않는다.
- 회원은 제공자와 제공자 회원 ID로만 찾는다. 카카오와 구글의 이메일이 같아도 별도 회원이며 연결하거나 합치지 않는다.
- 새로 가입했는데 기존 기록이 보이지 않으면 다른 제공자로 가입했을 수 있다고 화면에서 안내한다.

#### 5.1.5 내 계정 조회 (API-007)

로그인한 회원의 계정 정보를 조회한다.

| 항목 | 내용 |
|---|---|
| 요청 | `GET /api/v1/me` |
| 권한 · 우선순위 | USER · P0 |
| 요구사항 | FR-003, FR-008 |
| 사용 화면 | 공통, SCR-13 |

**응답**: `200` 내 계정 (6.2)

```json
{
  "id": "0193a1b2-0001-7000-8000-000000000001",
  "provider": "kakao",
  "provider_email": "choco@example.com",
  "pet_id": "0193a1b2-0001-7000-8000-000000000001",
  "created_at": "2026-12-18T01:00:00Z"
}
```

#### 5.1.6 알림 설정 조회 (API-011)

알림용 이메일과 수신 설정을 조회한다.

| 항목 | 내용 |
|---|---|
| 요청 | `GET /api/v1/me/notification-settings` |
| 권한 · 우선순위 | USER · P0 |
| 요구사항 | FR-007, FR-070 |
| 사용 화면 | SCR-12, SCR-13 |

**응답**: `200` 알림 설정 (6.3)

```json
{
  "email": "alarm@example.com",
  "email_verified": true,
  "email_enabled": true
}
```

#### 5.1.7 알림용 이메일 등록·변경 (API-012)

주소를 저장하고 확인 메일을 보낸다. 같은 주소로 다시 호출하면 메일을 다시 보낸다.

| 항목 | 내용 |
|---|---|
| 요청 | `PUT /api/v1/me/notification-settings/email` |
| 권한 · 우선순위 | USER · P0 |
| 요구사항 | FR-007, NFR-025 |
| 사용 화면 | SCR-13 |

**Request Body**

| 필드명 | 타입 | 필수 | 제약 조건 | 설명 |
|---|---|---|---|---|
| `email` | string | Y | 이메일 형식, 최대 254자 | 알림을 받을 주소 |

```json
{
  "email": "alarm@example.com"
}
```

**응답**: `200` 알림 설정 (6.3). 예시는 5.1.6 참조

**이 API의 오류**

| 상태 코드 | 오류 코드 | 발생 조건 |
|---|---|---|
| 429 | `too_many_requests` | 짧은 시간에 너무 많이 요청함 |

**처리 규칙**

- 주소가 바뀌면 수신 확인과 이메일 알림 사용을 모두 해제한다.
- 이미 확인한 주소를 다시 보내면 메일을 보내지 않고 현재 설정을 돌려준다.

#### 5.1.8 알림 설정 변경 (API-013)

이메일 알림 사용 여부를 바꾼다.

| 항목 | 내용 |
|---|---|
| 요청 | `PATCH /api/v1/me/notification-settings` |
| 권한 · 우선순위 | USER · P0 |
| 요구사항 | FR-007, FR-070 |
| 사용 화면 | SCR-12, SCR-13 |

**Request Body**

| 필드명 | 타입 | 필수 | 제약 조건 | 설명 |
|---|---|---|---|---|
| `email_enabled` | boolean | Y | - | 이메일 알림 사용 여부 |

```json
{
  "email_enabled": true
}
```

**응답**: `200` 알림 설정 (6.3). 예시는 5.1.6 참조

**이 API의 오류**

| 상태 코드 | 오류 코드 | 발생 조건 |
|---|---|---|
| 409 | `invalid_status` | 현재 상태에서 할 수 없는 작업 |

**처리 규칙**

- 수신 확인 전에 true로 보내면 `invalid_status`로 거절한다.
- 일정 알림 시각은 당일 오전 6시(한국 시각)로 고정이라 바꾸는 API가 없다. 앱 알림은 끌 수 없다.

#### 5.1.9 알림용 이메일 수신 확인 (API-014)

확인 메일의 토큰으로 수신 확인을 마친다.

| 항목 | 내용 |
|---|---|
| 요청 | `POST /api/v1/notification-email-verifications` |
| 권한 · 우선순위 | PUBLIC · P0 |
| 요구사항 | FR-007, NFR-025 |
| 사용 화면 | 메일 링크 |

**Request Body**

| 필드명 | 타입 | 필수 | 제약 조건 | 설명 |
|---|---|---|---|---|
| `token` | string | Y | 최대 200자 | 메일 링크에 담긴 값 |

```json
{
  "token": "token-in-mail"
}
```

**응답**: `204` 본문 없음

**이 API의 오류**

| 상태 코드 | 오류 코드 | 발생 조건 |
|---|---|---|
| 400 | `invalid_token` | 확인 링크가 만료됐거나 이미 사용됨 |

**처리 규칙**

- 로그인하지 않은 기기에서 눌러도 확인된다. 로그인은 시키지 않는다.
- 수신 확인을 로그인, 계정 복구, 계정 연결에 쓰지 않는다.
- 메일 링크는 화면을 열고, 화면이 이 API를 호출한다. 메일 프로그램이 링크를 미리 열어 자동 확인되는 일을 막기 위해서이다.

#### 5.1.10 회원 탈퇴 (API-015)

계정과 모든 기록을 삭제한다. 복구할 수 없다.

| 항목 | 내용 |
|---|---|
| 요청 | `POST /api/v1/me/withdrawal` |
| 권한 · 우선순위 | USER · P1 |
| 요구사항 | FR-009(P1), NFR-003, NFR-010 |
| 사용 화면 | SCR-13 |

**Request Body**

| 필드명 | 타입 | 필수 | 제약 조건 | 설명 |
|---|---|---|---|---|
| `confirm` | boolean | Y | 반드시 true | 복구할 수 없음을 확인했는지 |

```json
{
  "confirm": true
}
```

**응답**: `202` 본문 없음

**이 API의 오류**

| 상태 코드 | 오류 코드 | 발생 조건 |
|---|---|---|
| 401 | `reauthentication_required` | 소셜 본인 확인이 필요하거나 5분이 지남 |

**처리 규칙**

- 가입한 제공자로 `mode=reauth` 소셜 인증을 5분 안에 마쳐야 한다.
- 응답하기 전에 모든 로그인 세션을 폐기하고 메일 발송과 앨범 만들기를 중지한다.
- 기록과 파일 삭제는 이어서 백그라운드로 처리한다. 실패하면 서버가 다시 시도하며, 유예·복구 기능은 없다.
- 응답 본문은 없다. 쿠키를 지우고 로그인 화면에서 탈퇴 완료를 안내한다.
- 백업은 저장 서비스의 보관 기간이 지나면 사라진다. 백업을 복원하면 탈퇴 이력을 다시 적용한다.

### 5.2 반려동물·홈

#### 5.2.1 반려동물 조회 (API-016)

내 반려동물을 조회한다. P0~P2에서는 0~1마리이다.

| 항목 | 내용 |
|---|---|
| 요청 | `GET /api/v1/pets` |
| 권한 · 우선순위 | USER · P0 |
| 요구사항 | FR-004, FR-010 |
| 사용 화면 | SCR-10, SCR-13 |

**응답**: `200` 반려동물 (6.4) 목록

```json
{
  "items": [
    {
      "id": "0193a1b2-0001-7000-8000-000000000001",
      "name": "초코",
      "species": "dog",
      "age_value": 3,
      "age_unit": "year",
      "age_reference_date": "2026-12-18",
      "birth_date": "2023-04-02",
      "adopted_on": null,
      "display_age": "3살",
      "profile_photo_url": null
    }
  ],
  "next_cursor": null
}
```

#### 5.2.2 반려동물 등록 (API-017)

반려동물을 등록한다.

| 항목 | 내용 |
|---|---|
| 요청 | `POST /api/v1/pets` |
| 권한 · 우선순위 | USER · P0 |
| 요구사항 | FR-004, FR-010, NFR-015 |
| 사용 화면 | SCR-10 |
| 중복 방지 | `Idempotency-Key` 헤더 필수 |

**Request Body**

| 필드명 | 타입 | 필수 | 제약 조건 | 설명 |
|---|---|---|---|---|
| `name` | string | Y | 1~20자 | 이름 |
| `species` | string | Y | - | 종류. 값: `dog`, `cat` |
| `age_value` | integer | Y | 0~480 | 나이 숫자 |
| `age_unit` | string | Y | - | 세 또는 개월. 값: `year`, `month` |
| `birth_date` | string (date) | N | 오늘까지 | 생년월일 |
| `adopted_on` | string (date) | N | 오늘까지 | 입양일 |

```json
{
  "name": "초코",
  "species": "dog",
  "age_value": 3,
  "age_unit": "year",
  "birth_date": "2023-04-02",
  "adopted_on": "2023-06-10"
}
```

**응답**: `201` 반려동물 (6.4)

```json
{
  "id": "0193a1b2-0001-7000-8000-000000000001",
  "name": "초코",
  "species": "dog",
  "age_value": 3,
  "age_unit": "year",
  "age_reference_date": "2026-12-18",
  "birth_date": "2023-04-02",
  "adopted_on": null,
  "display_age": "3살",
  "profile_photo_url": null
}
```

**이 API의 오류**

| 상태 코드 | 오류 코드 | 발생 조건 |
|---|---|---|
| 409 | `pet_already_registered` | 반려동물을 이미 등록한 적이 있음 |
| 400 | `age_birth_mismatch` | 입력한 나이와 생년월일이 맞지 않음 |

**처리 규칙**

- 계정당 한 번만 등록할 수 있다. 등록 이력이 있으면 지금 반려동물이 없어도 거절한다.
- 나이 기준일은 서버가 오늘 날짜(한국 시각)로 넣는다.
- 생년월일로 계산한 나이와 입력 나이가 같은 단위에서 1 넘게 차이 나면 거절하고 계산한 나이를 `message`에 담는다.

#### 5.2.3 반려동물 수정 (API-018)

반려동물 정보를 고친다.

| 항목 | 내용 |
|---|---|
| 요청 | `PATCH /api/v1/pets/{pet_id}` |
| 권한 · 우선순위 | OWNER · P0 |
| 요구사항 | FR-010 |
| 사용 화면 | SCR-10 |

**경로 변수**: `pet_id` (반려동물 ID)

**Request Body**

| 필드명 | 타입 | 필수 | 제약 조건 | 설명 |
|---|---|---|---|---|
| `name` | string | N | 1~20자 | 이름 |
| `species` | string | N | - | 종류. 값: `dog`, `cat` |
| `age_value` | integer | N | 0~480 | 나이 숫자 |
| `age_unit` | string | N | - | 세 또는 개월. 값: `year`, `month` |
| `birth_date` | string (date) | N | 오늘까지 | 생년월일 |
| `adopted_on` | string (date) | N | 오늘까지 | 입양일 |

```json
{
  "name": "초코",
  "species": "dog",
  "age_value": 3,
  "age_unit": "year",
  "birth_date": "2023-04-02",
  "adopted_on": "2023-06-10"
}
```

**응답**: `200` 반려동물 (6.4). 예시는 5.2.2 참조

**이 API의 오류**

| 상태 코드 | 오류 코드 | 발생 조건 |
|---|---|---|
| 400 | `age_birth_mismatch` | 입력한 나이와 생년월일이 맞지 않음 |

**처리 규칙**

- 보낸 필드만 바꾼다. `birth_date`나 `adopted_on`에 null을 보내면 지운다.
- 나이를 바꾸면 나이 기준일도 오늘로 바꾼다.

#### 5.2.4 홈 요약 조회 (API-019)

홈 화면에 필요한 최근 기록과 일정을 한 번에 조회한다.

| 항목 | 내용 |
|---|---|
| 요청 | `GET /api/v1/pets/{pet_id}/home` |
| 권한 · 우선순위 | OWNER · P0 |
| 요구사항 | FR-017 |
| 사용 화면 | SCR-02 |

**경로 변수**: `pet_id` (반려동물 ID)

**응답**: `200` 홈 요약 (6.40)

```json
{
  "recent_posts": [
    {
      "id": "0193a1b2-0060-7000-8000-000000000060",
      "content": "초코랑 공원에서 산책했어",
      "photos": [
        {
          "id": "0193a1b2-0061-7000-8000-000000000061",
          "post_id": "0193a1b2-0060-7000-8000-000000000060",
          "position": 1,
          "image_url": "/api/v1/pets/0193a1b2-0001-7000-8000-000000000001/photos/0193a1b2-0061-7000-8000-000000000061/image",
          "thumbnail_url": "/api/v1/pets/0193a1b2-0001-7000-8000-000000000001/photos/0193a1b2-0061-7000-8000-000000000061/image?size=thumbnail",
          "width": 2048,
          "height": 1536,
          "comment": "첫눈 오는 날 산책",
          "taken_on": null,
          "taken_source": null,
          "posted_at": "2026-12-18T01:00:00Z",
          "review_status": "passed",
          "review_reason": null
        }
      ],
      "tags": [
        "공원"
      ],
      "activity_date": "2026-12-18",
      "activity_date_source": "posting_default",
      "posted_at": "2026-12-18T01:00:00Z",
      "activity": {
        "type": "activity",
        "id": "0193a1b2-0051-7000-8000-000000000051",
        "date": "2026-12-18"
      }
    }
  ],
  "recent_activities": [
    {
      "id": "0193a1b2-0051-7000-8000-000000000051",
      "activity_type": "walk",
      "title": "공원 산책",
      "description": null,
      "occurred_on": "2026-12-18",
      "date_source": "posting_default",
      "time_of_day": null,
      "occurred_time": null,
      "posted_at": "2026-12-18T01:00:00Z",
      "input_source": "text",
      "feed_posts": [
        {
          "type": "feed_post",
          "id": "0193a1b2-0060-7000-8000-000000000060",
          "date": "2026-12-18"
        }
      ]
    }
  ],
  "recent_health_notes": [
    {
      "id": "0193a1b2-0074-7000-8000-000000000074",
      "noted_on": "2026-12-18",
      "note_type": "symptom",
      "content": "산책 후 기침을 두 번 했어요.",
      "medical_visit_id": null
    }
  ],
  "recent_medical_visits": [
    {
      "id": "0193a1b2-0071-7000-8000-000000000071",
      "activity": {
        "type": "activity",
        "id": "0193a1b2-0053-7000-8000-000000000053",
        "date": "2026-11-15"
      },
      "visited_on": "2026-11-15",
      "hospital_name": "튼튼동물병원",
      "visit_type": "vaccination",
      "summary": "종합백신 2차 접종",
      "items": [
        {
          "category": "vaccination",
          "name": "DHPPL 2차",
          "value": null,
          "unit": null,
          "note": null
        }
      ],
      "document_type": "diagnosis",
      "entry_method": "extracted",
      "approved_at": "2026-12-18T01:00:00Z"
    }
  ],
  "upcoming_occurrences": [
    {
      "id": "0193a1b2-0102-7000-8000-000000000102",
      "schedule_id": "0193a1b2-0101-7000-8000-000000000101",
      "title": "심장사상충 예방약",
      "schedule_type": "medication",
      "occurs_on": "2027-01-10",
      "start_time": "20:00",
      "is_recurring": true,
      "recurrence_text": "매월 10일",
      "status": "planned",
      "activity": null,
      "remind_at": "2027-01-09T21:00:00Z"
    }
  ]
}
```

**처리 규칙**

- 기록이 없으면 각 목록을 빈 배열로 준다.
- 다가오는 일정은 오늘 이후의 예정 회차를 날짜순으로 준다.

### 5.3 챗봇

#### 5.3.1 대화 시작 (API-020)

새 대화를 만든다.

| 항목 | 내용 |
|---|---|
| 요청 | `POST /api/v1/conversations` |
| 권한 · 우선순위 | USER · P0 |
| 요구사항 | FR-018, FR-026(P1) |
| 사용 화면 | SCR-03 |

**응답**: `201` 대화 (6.5)

```json
{
  "id": "0193a1b2-0031-7000-8000-000000000031",
  "title": "첫눈 산책 기록",
  "state": "idle",
  "last_message_at": "2026-12-18T01:00:00Z",
  "created_at": "2026-12-18T01:00:00Z"
}
```

**이 API의 오류**

| 상태 코드 | 오류 코드 | 발생 조건 |
|---|---|---|
| 409 | `pet_required` | 반려동물을 아직 등록하지 않음 |

**처리 규칙**

- 이전 대화의 피드 검색 조건을 이어받지 않는다.
- 제목은 첫 메시지를 보낼 때 서버가 정한다.

#### 5.3.2 대화 목록 조회 (API-021)

과거 대화를 최근 대화순으로 조회한다.

| 항목 | 내용 |
|---|---|
| 요청 | `GET /api/v1/conversations` |
| 권한 · 우선순위 | USER · P1 |
| 요구사항 | FR-025(P1) |
| 사용 화면 | SCR-03 |

**Query Parameter**

| 이름 | 타입 | 필수 | 제약 조건 | 설명 |
|---|---|---|---|---|
| `limit` | integer | N | 1~100, 기본 20 | 한 번에 받을 개수 |
| `cursor` | string | N | 직전 응답의 next_cursor | 다음 페이지 위치 |

**응답**: `200` 대화 (6.5) 목록

```json
{
  "items": [
    {
      "id": "0193a1b2-0031-7000-8000-000000000031",
      "title": "첫눈 산책 기록",
      "state": "idle",
      "last_message_at": "2026-12-18T01:00:00Z",
      "created_at": "2026-12-18T01:00:00Z"
    }
  ],
  "next_cursor": null
}
```

**처리 규칙**

- 메시지가 한 번도 없는 대화는 뺀다.
- '오늘', '이번 주' 같은 묶음은 프론트엔드가 만든다.

#### 5.3.3 대화 상세 조회 (API-022)

대화와 마지막 피드 검색 조건을 조회한다.

| 항목 | 내용 |
|---|---|
| 요청 | `GET /api/v1/conversations/{conversation_id}` |
| 권한 · 우선순위 | OWNER · P1 |
| 요구사항 | FR-025(P1), FR-027(P1) |
| 사용 화면 | SCR-03 |

**경로 변수**: `conversation_id` (대화 ID)

**응답**: `200` 대화 상세 (6.7)

```json
{
  "id": "0193a1b2-0031-7000-8000-000000000031",
  "title": "작년 여름 사진 찾기",
  "state": "idle",
  "last_message_at": "2026-12-18T01:00:00Z",
  "created_at": "2026-12-18T01:00:00Z",
  "search_conditions": {
    "date_from": "2025-06-01",
    "date_to": "2025-08-31",
    "activity_types": [
      "walk"
    ],
    "tags": [],
    "keywords": [
      "바다"
    ]
  },
  "search_post_ids": [
    "0193a1b2-0060-7000-8000-000000000060"
  ]
}
```

#### 5.3.4 대화 삭제 (API-023)

대화를 삭제한다.

| 항목 | 내용 |
|---|---|
| 요청 | `DELETE /api/v1/conversations/{conversation_id}` |
| 권한 · 우선순위 | OWNER · P1 |
| 요구사항 | FR-026(P1), NFR-005 |
| 사용 화면 | SCR-03 |

**경로 변수**: `conversation_id` (대화 ID)

**응답**: `204` 본문 없음

**처리 규칙**

- 메시지와 검색 조건만 지운다. 대화로 저장한 게시물, 활동, 사진, 건강 기록, 일정은 남는다.

#### 5.3.5 메시지 조회 (API-024)

대화의 메시지를 최신순으로 조회한다.

| 항목 | 내용 |
|---|---|
| 요청 | `GET /api/v1/conversations/{conversation_id}/messages` |
| 권한 · 우선순위 | OWNER · P0 |
| 요구사항 | FR-045, FR-025(P1) |
| 사용 화면 | SCR-03 |

**경로 변수**: `conversation_id` (대화 ID)

**Query Parameter**

| 이름 | 타입 | 필수 | 제약 조건 | 설명 |
|---|---|---|---|---|
| `limit` | integer | N | 1~100, 기본 20 | 한 번에 받을 개수 |
| `cursor` | string | N | 직전 응답의 next_cursor | 다음 페이지 위치 |

**응답**: `200` 메시지 (6.12) 목록

```json
{
  "items": [
    {
      "id": "0193a1b2-0042-7000-8000-000000000042",
      "role": "assistant",
      "content": "산책 기록을 저장했어요.",
      "input_source": null,
      "photo_upload_id": null,
      "photo_ids": [],
      "cards": [
        {
          "kind": "saved",
          "title": "산책 기록을 저장했어요",
          "body": null,
          "target": {
            "type": "activity",
            "id": "0193a1b2-0051-7000-8000-000000000051",
            "date": "2026-12-18"
          },
          "target_deleted": false,
          "details": [
            {
              "label": "활동일",
              "value": "2026-12-18",
              "badge": "posting_default"
            }
          ],
          "post_ids": [],
          "photo_upload_id": null,
          "actions": []
        }
      ],
      "sources": [],
      "created_at": "2026-12-18T01:00:00Z"
    }
  ],
  "next_cursor": null
}
```

**처리 규칙**

- 화면에는 받은 순서를 뒤집어 오래된 것부터 보여준다.
- 내부 프롬프트와 분류 과정은 응답에 넣지 않는다.

#### 5.3.6 메시지 보내기 (API-025)

글, 사진, 확인한 음성 전사문을 보내 기록·일정·질문을 처리한다. 활동, 건강 메모, 몸무게, 일정, 글 게시물을 새로 만드는 입구이다.

| 항목 | 내용 |
|---|---|
| 요청 | `POST /api/v1/conversations/{conversation_id}/messages` |
| 권한 · 우선순위 | OWNER · P0 |
| 요구사항 | FR-019, FR-020, FR-024, FR-028, FR-042~045, FR-047, FR-065, FR-066, FR-073~075, FR-027(P1), NFR-013, NFR-017, NFR-019, NFR-023 |
| 사용 화면 | SCR-03 |
| 중복 방지 | `Idempotency-Key` 헤더 필수 |

**경로 변수**: `conversation_id` (대화 ID)

**Request Body**

| 필드명 | 타입 | 필수 | 제약 조건 | 설명 |
|---|---|---|---|---|
| `content` | string | N | 최대 2,000자. 사진이 없으면 필수 | 보낼 글 |
| `input_source` | string | Y | - | 직접 쓴 글이면 text, 전사문이면 voice. 값: `text`, `voice` |
| `photo_upload_id` | string (uuid) | N | 먼저 올린 내 업로드 | 함께 보낼 사진 업로드 |

```json
{
  "content": "초코랑 공원에서 산책했어",
  "input_source": "text",
  "photo_upload_id": "0193a1b2-0160-7000-8000-000000000160"
}
```

**응답**: `200` 챗봇 응답 (6.13)

```json
{
  "user_message": {
    "id": "0193a1b2-0041-7000-8000-000000000041",
    "role": "user",
    "content": "초코랑 공원에서 산책했어",
    "input_source": "text",
    "photo_upload_id": null,
    "photo_ids": [],
    "cards": [],
    "sources": [],
    "created_at": "2026-12-18T01:00:00Z"
  },
  "assistant_message": {
    "id": "0193a1b2-0042-7000-8000-000000000042",
    "role": "assistant",
    "content": "산책 기록을 저장했어요.",
    "input_source": null,
    "photo_upload_id": null,
    "photo_ids": [],
    "cards": [
      {
        "kind": "saved",
        "title": "산책 기록을 저장했어요",
        "body": null,
        "target": {
          "type": "activity",
          "id": "0193a1b2-0051-7000-8000-000000000051",
          "date": "2026-12-18"
        },
        "target_deleted": false,
        "details": [
          {
            "label": "활동일",
            "value": "2026-12-18",
            "badge": "posting_default"
          }
        ],
        "post_ids": [],
        "photo_upload_id": null,
        "actions": []
      }
    ],
    "sources": [],
    "created_at": "2026-12-18T01:00:00Z"
  },
  "conversation_state": "idle"
}
```

**이 API의 오류**

| 상태 코드 | 오류 코드 | 발생 조건 |
|---|---|---|
| 404 | `not_found` | 대상이 없거나 다른 회원의 기록임 (본문에 넣은 ID도 확인한다) |
| 429 | `too_many_requests` | 짧은 시간에 너무 많이 요청함 |
| 503 | `ai_unavailable` | AI 서비스 장애 또는 비용 한도 도달 |
| 504 | `ai_timeout` | AI 응답 시간 초과 |

**처리 규칙**

- 한 문장에 여러 내용이 있으면 나눠 저장한다. "병원 다녀왔고 기침했어"는 병원 활동 1건과 건강 메모 1건이 된다.
- 활동을 말하면 활동과 피드 게시물을 함께 저장한다. 사진이 없어도 글 게시물로 남는다. 증상·투약·몸무게·일정만 말했으면 게시물을 만들지 않는다.
- 사진을 함께 보내면 `photo_review` 카드를 바로 주고, 게시물과 활동은 검수와 그룹 확인이 끝난 뒤 저장한다. 화면은 '사진 업로드 조회'로 진행 상태를 확인한다. 같은 글에 있는 건강 메모, 몸무게, 일정은 기다리지 않고 저장한다.
- 사진만 보내면 게시물만 만들고 활동은 만들지 않는다.
- 명확한 내용은 바로 저장하고 `saved` 카드를 준다. 단위·날짜처럼 모호한 값은 저장하지 않고 `question` 카드로 그 값만 묻는다. 이때 명확한 나머지는 먼저 저장한다.
- 기록을 저장한 뒤 빠진 내용이 있으면 `follow_up` 카드로 한 번에 하나만 이어서 묻는다(예: "산책은 얼마나 했어요?"). 답하면 새 기록을 만들지 않고 방금 저장한 기록을 보충한다.
- 후속 질문에 답하지 않거나 다른 이야기를 해도 저장한 기록은 그대로이며 같은 질문을 되풀이하지 않는다. 증상을 듣고 진단을 유도하는 질문은 하지 않는다.
- 날짜를 말하지 않으면 활동일은 오늘(한국 시각)이며 `date_source`는 posting_default이다. 시간대는 추측하지 않는다.
- 같은 날 몸무게를 다시 말하면 그날 값을 바꾸고 카드에 알린다.
- 음식·질병 질문은 검수된 자료로만 답하고 `sources`를 함께 준다. 질문과 답변을 건강 기록으로 저장하지 않는다.
- 실제 섭취나 섭취 의심이면 `warning` 카드를 준다. 자료 검색에 실패해도 동물병원 연락 권고는 반드시 보여주고, 기록 저장도 막지 않는다.
- 진단·처방·투약량 요청과 지원하지 않는 이야기는 `notice` 카드로 안내한다.
- AI 호출이 실패하면 메시지와 기록을 모두 저장하지 않고 오류를 준다. 프론트엔드는 '저장 실패' 카드를 보여주고 같은 `Idempotency-Key`로 다시 보낸다.

#### 5.3.7 카드 버튼 응답 (API-026)

되묻는 카드의 버튼을 누른다. 사진 그룹은 '사진 그룹 확인'으로 답한다.

| 항목 | 내용 |
|---|---|
| 요청 | `POST /api/v1/conversations/{conversation_id}/actions` |
| 권한 · 우선순위 | OWNER · P0 |
| 요구사항 | FR-020, FR-024, FR-047, NFR-017 |
| 사용 화면 | SCR-03 |
| 중복 방지 | `Idempotency-Key` 헤더 필수 |

**경로 변수**: `conversation_id` (대화 ID)

**Request Body**

| 필드명 | 타입 | 필수 | 제약 조건 | 설명 |
|---|---|---|---|---|
| `action_id` | string | Y | 카드 `actions`의 id | 누른 버튼 |

```json
{
  "action_id": "confirm"
}
```

**응답**: `200` 챗봇 응답 (6.13). 예시는 5.3.6 참조

**이 API의 오류**

| 상태 코드 | 오류 코드 | 발생 조건 |
|---|---|---|
| 409 | `action_expired` | 이미 답했거나 지나간 카드의 버튼 |
| 429 | `too_many_requests` | 짧은 시간에 너무 많이 요청함 |
| 503 | `ai_unavailable` | AI 서비스 장애 또는 비용 한도 도달 |
| 504 | `ai_timeout` | AI 응답 시간 초과 |

**처리 규칙**

- 대화 상태가 awaiting_clarification일 때만 쓸 수 있다. 글로 답할 때는 메시지 보내기 API를 쓴다.
- 취소를 누르면 아무것도 저장하지 않고 대화 상태를 idle로 바꾼다.

#### 5.3.8 음성 전사 (API-027)

음성을 글로 바꾼다. 기록은 만들지 않는다.

| 항목 | 내용 |
|---|---|
| 요청 | `POST /api/v1/pets/{pet_id}/voice-transcriptions` |
| 권한 · 우선순위 | OWNER · P0 |
| 요구사항 | FR-022, NFR-005 |
| 사용 화면 | SCR-03 |

**경로 변수**: `pet_id` (반려동물 ID)

**Request Body** (`multipart/form-data`)

| 필드명 | 타입 | 필수 | 제약 조건 | 설명 |
|---|---|---|---|---|
| `audio` | file | Y | webm·m4a·mp3·wav, 최대 10MB, 30초 | 녹음 파일 |

**응답**: `200` 전사 결과 (6.14)

```json
{
  "transcript": "오늘 저녁에 산책 이십 분 했어"
}
```

**이 API의 오류**

| 상태 코드 | 오류 코드 | 발생 조건 |
|---|---|---|
| 413 | `file_too_large` | 파일 크기 초과 |
| 415 | `unsupported_file_type` | 지원하지 않는 파일 형식 |
| 429 | `too_many_requests` | 짧은 시간에 너무 많이 요청함 |
| 503 | `ai_unavailable` | AI 서비스 장애 또는 비용 한도 도달 |
| 504 | `ai_timeout` | AI 응답 시간 초과 |

**처리 규칙**

- 성공, 실패, 취소와 관계없이 응답하기 전에 음성 원본을 지운다.
- 전사문은 DB와 로그에 남기지 않는다. 보호자가 고쳐서 보낸 메시지만 저장된다.
- 실패하면 프론트엔드는 다시 말하기와 글 입력을 함께 보여준다.
- 말하는 동안 자막처럼 보여주는 방식(FR-022)은 STT 제공자를 정한 뒤 확정한다. 이 API는 녹음을 마친 뒤의 최종 전사에 쓴다.

### 5.4 활동

#### 5.4.1 활동 목록 조회 (API-028)

활동을 활동일 최신순으로 조회한다. 일정이나 게시물에 연결할 활동을 고를 때 쓴다.

| 항목 | 내용 |
|---|---|
| 요청 | `GET /api/v1/pets/{pet_id}/activities` |
| 권한 · 우선순위 | OWNER · P0 |
| 요구사항 | FR-042, FR-064, FR-067, FR-040(P1) |
| 사용 화면 | SCR-04, SCR-08 |

**경로 변수**: `pet_id` (반려동물 ID)

**Query Parameter**

| 이름 | 타입 | 필수 | 제약 조건 | 설명 |
|---|---|---|---|---|
| `date_from` | string (date) | N | - | 시작일 |
| `date_to` | string (date) | N | date_from과 같거나 이후 | 종료일 |
| `activity_type` | string | N | - | 활동 유형. 값: `walk`, `vet`, `grooming`, `other` |
| `limit` | integer | N | 1~100, 기본 20 | 한 번에 받을 개수 |
| `cursor` | string | N | 직전 응답의 next_cursor | 다음 페이지 위치 |

**응답**: `200` 활동 (6.15) 목록

```json
{
  "items": [
    {
      "id": "0193a1b2-0051-7000-8000-000000000051",
      "activity_type": "walk",
      "title": "공원 산책",
      "description": null,
      "occurred_on": "2026-12-18",
      "date_source": "posting_default",
      "time_of_day": null,
      "occurred_time": null,
      "posted_at": "2026-12-18T01:00:00Z",
      "input_source": "text",
      "feed_posts": [
        {
          "type": "feed_post",
          "id": "0193a1b2-0060-7000-8000-000000000060",
          "date": "2026-12-18"
        }
      ]
    }
  ],
  "next_cursor": null
}
```

#### 5.4.2 활동 상세 조회 (API-029)

활동 1건을 조회한다.

| 항목 | 내용 |
|---|---|
| 요청 | `GET /api/v1/pets/{pet_id}/activities/{activity_id}` |
| 권한 · 우선순위 | OWNER · P0 |
| 요구사항 | FR-045, FR-046, FR-064 |
| 사용 화면 | SCR-04, SCR-08 |

**경로 변수**: `pet_id` (반려동물 ID), `activity_id` (활동 ID)

**응답**: `200` 활동 (6.15)

```json
{
  "id": "0193a1b2-0051-7000-8000-000000000051",
  "activity_type": "walk",
  "title": "공원 산책",
  "description": null,
  "occurred_on": "2026-12-18",
  "date_source": "posting_default",
  "time_of_day": null,
  "occurred_time": null,
  "posted_at": "2026-12-18T01:00:00Z",
  "input_source": "text",
  "feed_posts": [
    {
      "type": "feed_post",
      "id": "0193a1b2-0060-7000-8000-000000000060",
      "date": "2026-12-18"
    }
  ]
}
```

#### 5.4.3 활동 수정 (API-030)

활동을 고친다.

| 항목 | 내용 |
|---|---|
| 요청 | `PATCH /api/v1/pets/{pet_id}/activities/{activity_id}` |
| 권한 · 우선순위 | OWNER · P0 |
| 요구사항 | FR-042, FR-044, FR-068, NFR-012 |
| 사용 화면 | SCR-03, SCR-08 |

**경로 변수**: `pet_id` (반려동물 ID), `activity_id` (활동 ID)

**Request Body**

| 필드명 | 타입 | 필수 | 제약 조건 | 설명 |
|---|---|---|---|---|
| `activity_type` | string | N | - | 활동 유형. 값: `walk`, `vet`, `grooming`, `other` |
| `title` | string | N | 1~60자 | 제목 |
| `description` | string | N | 최대 2,000자 | 설명 |
| `occurred_on` | string (date) | N | 오늘까지 | 활동일 |
| `time_of_day` | string | N | null이면 미입력 | 시간대. 값: `morning`, `afternoon`, `evening` |
| `occurred_time` | string (HH:MM) | N | null이면 미입력 | 정확한 시각 |

```json
{
  "activity_type": "walk",
  "title": "저녁 공원 산책",
  "description": "첫눈을 밟으며 걸음",
  "occurred_on": "2026-12-17",
  "time_of_day": "evening",
  "occurred_time": "19:30"
}
```

**응답**: `200` 활동 (6.15). 예시는 5.4.2 참조

**처리 규칙**

- 보낸 필드만 바꾼다.
- 활동일을 바꾸면 `date_source`가 user로 바뀌고 캘린더와 통계에 바로 반영된다.
- 연결된 게시물의 날짜와 글은 바꾸지 않는다.

#### 5.4.4 활동 삭제 (API-031)

활동을 삭제한다.

| 항목 | 내용 |
|---|---|
| 요청 | `DELETE /api/v1/pets/{pet_id}/activities/{activity_id}` |
| 권한 · 우선순위 | OWNER · P0 |
| 요구사항 | FR-042 |
| 사용 화면 | SCR-03, SCR-08 |

**경로 변수**: `pet_id` (반려동물 ID), `activity_id` (활동 ID)

**응답**: `204` 본문 없음

**처리 규칙**

- 연결된 게시물과 진료 기록은 남고 연결만 풀린다. 완료한 일정의 상태도 그대로이다.

### 5.5 통합 피드·사진

#### 5.5.1 사진 올리기 (API-032)

사진 1~10장을 올리고 2장씩 AI 검수를 시작한다. 아직 피드에 저장하지 않는다.

| 항목 | 내용 |
|---|---|
| 요청 | `POST /api/v1/pets/{pet_id}/photo-uploads` |
| 권한 · 우선순위 | OWNER · P0 |
| 요구사항 | FR-028, FR-030, FR-032, FR-035, FR-039(P1), NFR-009, NFR-026, NFR-044 |
| 사용 화면 | SCR-03 |
| 중복 방지 | `Idempotency-Key` 헤더 필수 |

**경로 변수**: `pet_id` (반려동물 ID)

**Request Body** (`multipart/form-data`)

| 필드명 | 타입 | 필수 | 제약 조건 | 설명 |
|---|---|---|---|---|
| `files` | file 배열 | Y | JPEG·PNG·WebP, 1~10장, 장당 최대 10MB | 사진 파일 |
| `taken_on` | string (date) | N | 오늘까지 | 보호자가 입력한 촬영일 |

**응답**: `202` 사진 업로드 (6.20)

```json
{
  "id": "0193a1b2-0160-7000-8000-000000000160",
  "status": "awaiting_confirmation",
  "photos": [
    {
      "id": "0193a1b2-0061-7000-8000-000000000061",
      "post_id": null,
      "position": null,
      "image_url": "/api/v1/pets/0193a1b2-0001-7000-8000-000000000001/photos/0193a1b2-0061-7000-8000-000000000061/image",
      "thumbnail_url": "/api/v1/pets/0193a1b2-0001-7000-8000-000000000001/photos/0193a1b2-0061-7000-8000-000000000061/image?size=thumbnail",
      "width": 2048,
      "height": 1536,
      "comment": "첫눈 오는 날 산책",
      "taken_on": null,
      "taken_source": null,
      "posted_at": "2026-12-18T01:00:00Z",
      "review_status": "passed",
      "review_reason": null
    }
  ],
  "reviewed_count": 1,
  "groups": [
    {
      "photo_ids": [
        "0193a1b2-0061-7000-8000-000000000061"
      ],
      "label": "공원 산책",
      "content": "공원에서 산책했어",
      "activity_type": "walk",
      "activity_key": "a1",
      "activity_date": "2026-12-18",
      "uncertain": false
    }
  ],
  "feed_posts": [],
  "expires_at": "2026-12-25T01:00:00Z"
}
```

**이 API의 오류**

| 상태 코드 | 오류 코드 | 발생 조건 |
|---|---|---|
| 413 | `file_too_large` | 파일 크기 초과 |
| 415 | `unsupported_file_type` | 지원하지 않는 파일 형식 |

**처리 규칙**

- 보내기를 누르면 이 API로 파일을 먼저 올리고, 받은 업로드 ID를 메시지의 `photo_upload_id`로 보낸다. 메시지를 보내야 저장 단계로 넘어간다.
- 화면은 11장 이상을 올리기 전에 막고 나눠 올리도록 안내한다. 서버도 거절한다.
- 한 장이라도 형식·용량 문제로 실패하면 모두 저장하지 않는다.
- 서버가 올린 순서대로 2장씩 나눠 검수하므로 10장이면 5번이다. 실패한 2장만 제한된 횟수로 다시 시도한다.
- 검수는 사진별 짧은 요약만 만들고, 전체 비교에는 요약만 쓴다. 원본 10장을 AI에 다시 보내지 않는다.
- 형식은 확장자가 아니라 파일 내용으로 확인하고, 위치·기기 정보를 지운 뒤 저장한다.
- 사진 정보(EXIF)의 촬영일 읽기는 P1이며 활동일을 바꾸지 않는다.

#### 5.5.2 사진 업로드 조회 (API-092)

검수 진행 상태와 제안한 그룹을 조회한다.

| 항목 | 내용 |
|---|---|
| 요청 | `GET /api/v1/pets/{pet_id}/photo-uploads/{upload_id}` |
| 권한 · 우선순위 | OWNER · P0 |
| 요구사항 | FR-030, FR-035, FR-036, NFR-026 |
| 사용 화면 | SCR-03 |

**경로 변수**: `pet_id` (반려동물 ID), `upload_id` (사진 업로드 ID)

**응답**: `200` 사진 업로드 (6.20). 예시는 5.5.1 참조

**처리 규칙**

- reviewing이면 2초마다 조회한다. 화면을 나가면 멈추고, 돌아오면 이어서 조회한다.
- 상황이 하나로 분명하면 서버가 바로 게시물과 활동을 저장하고 completed로 바꾼다. 대화에는 `saved` 카드를 남긴다.
- 서로 다른 상황이 섞였거나 확실하지 않으면 awaiting_confirmation에서 멈춘다. 전체 사진의 그룹 미리보기를 보여준다.
- 검수가 끝까지 실패하면 전체를 한 그룹으로 제안하고 보호자가 직접 나누게 한다. 사진은 버리지 않는다.

#### 5.5.3 사진 그룹 확인 (API-093)

보호자가 확인하거나 고친 그룹대로 게시물과 활동을 저장한다.

| 항목 | 내용 |
|---|---|
| 요청 | `POST /api/v1/pets/{pet_id}/photo-uploads/{upload_id}/confirmation` |
| 권한 · 우선순위 | OWNER · P0 |
| 요구사항 | FR-020, FR-024, FR-030, FR-036, FR-043, FR-046, NFR-003, NFR-016, NFR-017 |
| 사용 화면 | SCR-03 |
| 중복 방지 | `Idempotency-Key` 헤더 필수 |

**경로 변수**: `pet_id` (반려동물 ID), `upload_id` (사진 업로드 ID)

**Request Body**

| 필드명 | 타입 | 필수 | 제약 조건 | 설명 |
|---|---|---|---|---|
| `groups` | object (확인한 그룹, 6.19) 배열 | Y | 1~10개 | 저장할 그룹 전체 |

```json
{
  "groups": [
    {
      "photo_ids": [
        "0193a1b2-0061-7000-8000-000000000061"
      ],
      "content": "공원에서 산책했어",
      "activity_type": "walk",
      "activity_key": "a1",
      "activity_date": "2026-12-18",
      "tags": [
        "공원"
      ]
    }
  ]
}
```

**응답**: `201` 피드 게시물 (6.17) 목록

```json
{
  "items": [
    {
      "id": "0193a1b2-0060-7000-8000-000000000060",
      "content": "초코랑 공원에서 산책했어",
      "photos": [
        {
          "id": "0193a1b2-0061-7000-8000-000000000061",
          "post_id": "0193a1b2-0060-7000-8000-000000000060",
          "position": 1,
          "image_url": "/api/v1/pets/0193a1b2-0001-7000-8000-000000000001/photos/0193a1b2-0061-7000-8000-000000000061/image",
          "thumbnail_url": "/api/v1/pets/0193a1b2-0001-7000-8000-000000000001/photos/0193a1b2-0061-7000-8000-000000000061/image?size=thumbnail",
          "width": 2048,
          "height": 1536,
          "comment": "첫눈 오는 날 산책",
          "taken_on": null,
          "taken_source": null,
          "posted_at": "2026-12-18T01:00:00Z",
          "review_status": "passed",
          "review_reason": null
        }
      ],
      "tags": [
        "공원"
      ],
      "activity_date": "2026-12-18",
      "activity_date_source": "posting_default",
      "posted_at": "2026-12-18T01:00:00Z",
      "activity": {
        "type": "activity",
        "id": "0193a1b2-0051-7000-8000-000000000051",
        "date": "2026-12-18"
      }
    }
  ],
  "next_cursor": null
}
```

**이 API의 오류**

| 상태 코드 | 오류 코드 | 발생 조건 |
|---|---|---|
| 409 | `invalid_status` | 현재 상태에서 할 수 없는 작업 |

**처리 규칙**

- awaiting_confirmation일 때만 쓸 수 있다.
- 올린 사진이 모두 정확히 한 그룹에 들어 있어야 한다. 빠지거나 겹치면 `validation_error`를 준다.
- 그룹 1개가 게시물 1개가 된다. `activity_key`가 같은 그룹은 같은 활동 1건에 연결하므로 게시물을 나눠도 횟수는 1회이다.
- `activity_type`이 null이면 게시물만 만들고 활동은 만들지 않는다.
- 모든 그룹을 한 트랜잭션으로 저장한다. 다시 시도해도 사진과 활동이 늘지 않는다.
- 저장하면 AI가 만든 요약과 제안을 지운다.

#### 5.5.4 사진 업로드 취소 (API-094)

저장하기 전의 업로드를 취소한다.

| 항목 | 내용 |
|---|---|
| 요청 | `DELETE /api/v1/pets/{pet_id}/photo-uploads/{upload_id}` |
| 권한 · 우선순위 | OWNER · P0 |
| 요구사항 | FR-024, FR-034 |
| 사용 화면 | SCR-03 |

**경로 변수**: `pet_id` (반려동물 ID), `upload_id` (사진 업로드 ID)

**응답**: `204` 본문 없음

**이 API의 오류**

| 상태 코드 | 오류 코드 | 발생 조건 |
|---|---|---|
| 409 | `invalid_status` | 현재 상태에서 할 수 없는 작업 |

**처리 규칙**

- 올린 사진 파일을 지운다. 이미 저장한 업로드는 취소할 수 없고 게시물을 삭제해야 한다.

#### 5.5.5 통합 피드 조회 (API-083)

사진 게시물과 글만 있는 기록을 활동일 최신순으로 조회한다.

| 항목 | 내용 |
|---|---|
| 요청 | `GET /api/v1/pets/{pet_id}/feed` |
| 권한 · 우선순위 | OWNER · P0 |
| 요구사항 | FR-031, FR-037, FR-038 |
| 사용 화면 | SCR-04 |

**경로 변수**: `pet_id` (반려동물 ID)

**Query Parameter**

| 이름 | 타입 | 필수 | 제약 조건 | 설명 |
|---|---|---|---|---|
| `date_from` | string (date) | N | - | 시작일 |
| `date_to` | string (date) | N | date_from과 같거나 이후 | 종료일 |
| `limit` | integer | N | 1~100, 기본 20 | 한 번에 받을 개수 |
| `cursor` | string | N | 직전 응답의 next_cursor | 다음 페이지 위치 |

**응답**: `200` 피드 게시물 (6.17) 목록. 예시는 5.5.3 참조

**처리 규칙**

- 확인하지 않은 업로드는 넣지 않는다.
- 날짜가 같으면 나중에 저장한 게시물을 먼저 준다.
- 이미지는 썸네일 주소로 먼저 보여주고, 넘겨 본 사진만 원본을 받는다.
- 사진이 1장이면 화면에 넘김 버튼을 보여주지 않는다.

#### 5.5.6 피드 월별 개수 조회 (API-084)

달마다 게시물과 사진이 몇 개인지 조회한다. 기록이 많을 때 원하는 달로 바로 이동하는 데 쓴다.

| 항목 | 내용 |
|---|---|
| 요청 | `GET /api/v1/pets/{pet_id}/feed/months` |
| 권한 · 우선순위 | OWNER · P0 |
| 요구사항 | FR-038 |
| 사용 화면 | SCR-04 |

**경로 변수**: `pet_id` (반려동물 ID)

**응답**: `200` 월별 개수 (6.29) 목록

```json
{
  "items": [
    {
      "month": "2026-12",
      "post_count": 12,
      "photo_count": 31
    }
  ],
  "next_cursor": null
}
```

**처리 규칙**

- 기록이 있는 달만 최신순으로 한 번에 준다. `next_cursor`는 항상 null이다.
- 달을 고르면 피드 조회에 그 달의 시작일과 종료일을 넣는다.

#### 5.5.7 피드 게시물 조회 (API-085)

게시물 1개를 조회한다.

| 항목 | 내용 |
|---|---|
| 요청 | `GET /api/v1/pets/{pet_id}/feed-posts/{post_id}` |
| 권한 · 우선순위 | OWNER · P0 |
| 요구사항 | FR-031, FR-045 |
| 사용 화면 | SCR-03, SCR-04 |

**경로 변수**: `pet_id` (반려동물 ID), `post_id` (피드 게시물 ID)

**응답**: `200` 피드 게시물 (6.17)

```json
{
  "id": "0193a1b2-0060-7000-8000-000000000060",
  "content": "초코랑 공원에서 산책했어",
  "photos": [
    {
      "id": "0193a1b2-0061-7000-8000-000000000061",
      "post_id": "0193a1b2-0060-7000-8000-000000000060",
      "position": 1,
      "image_url": "/api/v1/pets/0193a1b2-0001-7000-8000-000000000001/photos/0193a1b2-0061-7000-8000-000000000061/image",
      "thumbnail_url": "/api/v1/pets/0193a1b2-0001-7000-8000-000000000001/photos/0193a1b2-0061-7000-8000-000000000061/image?size=thumbnail",
      "width": 2048,
      "height": 1536,
      "comment": "첫눈 오는 날 산책",
      "taken_on": null,
      "taken_source": null,
      "posted_at": "2026-12-18T01:00:00Z",
      "review_status": "passed",
      "review_reason": null
    }
  ],
  "tags": [
    "공원"
  ],
  "activity_date": "2026-12-18",
  "activity_date_source": "posting_default",
  "posted_at": "2026-12-18T01:00:00Z",
  "activity": {
    "type": "activity",
    "id": "0193a1b2-0051-7000-8000-000000000051",
    "date": "2026-12-18"
  }
}
```

#### 5.5.8 피드 게시물 수정 (API-086)

글, 태그, 활동일을 고친다.

| 항목 | 내용 |
|---|---|
| 요청 | `PATCH /api/v1/pets/{pet_id}/feed-posts/{post_id}` |
| 권한 · 우선순위 | OWNER · P0 |
| 요구사항 | FR-029, FR-032, FR-033 |
| 사용 화면 | SCR-04 |

**경로 변수**: `pet_id` (반려동물 ID), `post_id` (피드 게시물 ID)

**Request Body**

| 필드명 | 타입 | 필수 | 제약 조건 | 설명 |
|---|---|---|---|---|
| `content` | string | N | 최대 2,000자. 사진이 없으면 비울 수 없음 | 기록 글 |
| `tags` | string 배열 | N | 최대 10개, 각 1~20자 | 태그 전체 목록 |
| `activity_date` | string (date) | N | 오늘까지 | 활동일 |
| `update_linked_activity` | boolean | N | 연결된 활동이 있고 활동일을 바꿀 때 필수 | 활동 날짜도 함께 바꿀지 |

```json
{
  "content": "첫눈 오는 날 공원",
  "tags": [
    "첫눈",
    "공원"
  ],
  "activity_date": "2026-12-17",
  "update_linked_activity": true
}
```

**응답**: `200` 피드 게시물 (6.17). 예시는 5.5.7 참조

**이 API의 오류**

| 상태 코드 | 오류 코드 | 발생 조건 |
|---|---|---|
| 409 | `activity_date_choice_required` | 연결된 활동의 날짜도 바꿀지 정해야 함 |

**처리 규칙**

- 연결된 활동이 있는데 `update_linked_activity` 없이 활동일을 바꾸면 아무것도 바꾸지 않고 `activity_date_choice_required`를 준다.
- true이면 활동일도 바꿔 캘린더와 통계에 반영하고, false이면 게시물 날짜만 바꾼다.
- 글이나 태그를 고쳐도 활동은 만들거나 바꾸지 않는다.

#### 5.5.9 피드 게시물 삭제 (API-087)

게시물과 담긴 사진을 삭제한다.

| 항목 | 내용 |
|---|---|
| 요청 | `DELETE /api/v1/pets/{pet_id}/feed-posts/{post_id}` |
| 권한 · 우선순위 | OWNER · P0 |
| 요구사항 | FR-034, NFR-012 |
| 사용 화면 | SCR-04 |

**경로 변수**: `pet_id` (반려동물 ID), `post_id` (피드 게시물 ID)

**Query Parameter**

| 이름 | 타입 | 필수 | 제약 조건 | 설명 |
|---|---|---|---|---|
| `delete_activity` | boolean | N | 연결된 활동이 있으면 필수 | 활동도 함께 지울지 |

**응답**: `204` 본문 없음

**이 API의 오류**

| 상태 코드 | 오류 코드 | 발생 조건 |
|---|---|---|
| 409 | `activity_delete_choice_required` | 연결된 활동도 지울지 정해야 함 |

**처리 규칙**

- 연결된 활동이 있는데 `delete_activity`가 없으면 아무것도 지우지 않고 `activity_delete_choice_required`를 준다.
- true이면 활동도 지운다. 같은 활동에 다른 게시물이나 진료 기록이 연결돼 있으면 활동은 남긴다.
- 건강 기록과 다른 게시물은 지우지 않는다. 한 장만 지울 때는 '사진 삭제'를 쓴다.

#### 5.5.10 사진 목록 조회 (API-033)

저장한 사진을 낱장으로 올린 순서의 최신순으로 조회한다. 사진만 모아 볼 때 쓴다.

| 항목 | 내용 |
|---|---|
| 요청 | `GET /api/v1/pets/{pet_id}/photos` |
| 권한 · 우선순위 | OWNER · P0 |
| 요구사항 | FR-031 |
| 사용 화면 | SCR-04 |

**경로 변수**: `pet_id` (반려동물 ID)

**Query Parameter**

| 이름 | 타입 | 필수 | 제약 조건 | 설명 |
|---|---|---|---|---|
| `limit` | integer | N | 1~100, 기본 20 | 한 번에 받을 개수 |
| `cursor` | string | N | 직전 응답의 next_cursor | 다음 페이지 위치 |

**응답**: `200` 사진 (6.16) 목록

```json
{
  "items": [
    {
      "id": "0193a1b2-0061-7000-8000-000000000061",
      "post_id": "0193a1b2-0060-7000-8000-000000000060",
      "position": 1,
      "image_url": "/api/v1/pets/0193a1b2-0001-7000-8000-000000000001/photos/0193a1b2-0061-7000-8000-000000000061/image",
      "thumbnail_url": "/api/v1/pets/0193a1b2-0001-7000-8000-000000000001/photos/0193a1b2-0061-7000-8000-000000000061/image?size=thumbnail",
      "width": 2048,
      "height": 1536,
      "comment": "첫눈 오는 날 산책",
      "taken_on": null,
      "taken_source": null,
      "posted_at": "2026-12-18T01:00:00Z",
      "review_status": "passed",
      "review_reason": null
    }
  ],
  "next_cursor": null
}
```

**처리 규칙**

- 확인하지 않은 업로드의 사진은 넣지 않는다.

#### 5.5.11 사진 상세 조회 (API-034)

사진 1장을 조회한다.

| 항목 | 내용 |
|---|---|
| 요청 | `GET /api/v1/pets/{pet_id}/photos/{photo_id}` |
| 권한 · 우선순위 | OWNER · P0 |
| 요구사항 | FR-031, FR-032 |
| 사용 화면 | SCR-04 |

**경로 변수**: `pet_id` (반려동물 ID), `photo_id` (사진 ID)

**응답**: `200` 사진 (6.16)

```json
{
  "id": "0193a1b2-0061-7000-8000-000000000061",
  "post_id": "0193a1b2-0060-7000-8000-000000000060",
  "position": 1,
  "image_url": "/api/v1/pets/0193a1b2-0001-7000-8000-000000000001/photos/0193a1b2-0061-7000-8000-000000000061/image",
  "thumbnail_url": "/api/v1/pets/0193a1b2-0001-7000-8000-000000000001/photos/0193a1b2-0061-7000-8000-000000000061/image?size=thumbnail",
  "width": 2048,
  "height": 1536,
  "comment": "첫눈 오는 날 산책",
  "taken_on": null,
  "taken_source": null,
  "posted_at": "2026-12-18T01:00:00Z",
  "review_status": "passed",
  "review_reason": null
}
```

#### 5.5.12 사진 파일 조회 (API-035)

사진 파일을 내려받는다.

| 항목 | 내용 |
|---|---|
| 요청 | `GET /api/v1/pets/{pet_id}/photos/{photo_id}/image` |
| 권한 · 우선순위 | OWNER · P0 |
| 요구사항 | FR-031, FR-037, NFR-004 |
| 사용 화면 | SCR-02~04 |

**경로 변수**: `pet_id` (반려동물 ID), `photo_id` (사진 ID)

**Query Parameter**

| 이름 | 타입 | 필수 | 제약 조건 | 설명 |
|---|---|---|---|---|
| `size` | string | N | 기본 original | 파일 크기. 값: `original`, `thumbnail` |

**응답**: `200` `image/jpeg` 파일

**처리 규칙**

- 로그인 쿠키로 주인을 확인한다. 주소를 알아도 다른 사람은 볼 수 없다.
- 브라우저에만 저장되도록 `Cache-Control: private`을 붙인다.

#### 5.5.13 사진 정보 수정 (API-036)

사진의 한 줄 설명과 촬영일을 고친다.

| 항목 | 내용 |
|---|---|
| 요청 | `PATCH /api/v1/pets/{pet_id}/photos/{photo_id}` |
| 권한 · 우선순위 | OWNER · P0 |
| 요구사항 | FR-029, FR-032 |
| 사용 화면 | SCR-04 |

**경로 변수**: `pet_id` (반려동물 ID), `photo_id` (사진 ID)

**Request Body**

| 필드명 | 타입 | 필수 | 제약 조건 | 설명 |
|---|---|---|---|---|
| `comment` | string | N | 최대 200자, null이면 지움 | 한 줄 설명 |
| `taken_on` | string (date) | N | 오늘까지, null이면 지움 | 촬영일 |

```json
{
  "comment": "첫눈 오는 날",
  "taken_on": "2026-12-17"
}
```

**응답**: `200` 사진 (6.16). 예시는 5.5.11 참조

**처리 규칙**

- 활동일과 태그는 '피드 게시물 수정'으로 고친다.

#### 5.5.14 사진 삭제 (API-037)

게시물에서 사진 1장을 삭제한다.

| 항목 | 내용 |
|---|---|
| 요청 | `DELETE /api/v1/pets/{pet_id}/photos/{photo_id}` |
| 권한 · 우선순위 | OWNER · P0 |
| 요구사항 | FR-034, NFR-012 |
| 사용 화면 | SCR-04 |

**경로 변수**: `pet_id` (반려동물 ID), `photo_id` (사진 ID)

**응답**: `204` 본문 없음

**처리 규칙**

- 연결된 활동은 남는다.
- 마지막 사진이면 글이 있을 때는 글 게시물로 남고, 글도 없으면 게시물을 함께 지운다.
- 이미 내려받은 앨범 파일은 바뀌지 않는다.

#### 5.5.15 게시물에 활동 연결 (API-038)

게시물을 기존 활동에 연결한다.

| 항목 | 내용 |
|---|---|
| 요청 | `PUT /api/v1/pets/{pet_id}/feed-posts/{post_id}/activity` |
| 권한 · 우선순위 | OWNER · P1 |
| 요구사항 | FR-040(P1) |
| 사용 화면 | SCR-04 |

**경로 변수**: `pet_id` (반려동물 ID), `post_id` (피드 게시물 ID)

**Request Body**

| 필드명 | 타입 | 필수 | 제약 조건 | 설명 |
|---|---|---|---|---|
| `activity_id` | string (uuid) | Y | 같은 반려동물의 활동 | 연결할 활동 |

```json
{
  "activity_id": "0193a1b2-0051-7000-8000-000000000051"
}
```

**응답**: `200` 피드 게시물 (6.17). 예시는 5.5.7 참조

**이 API의 오류**

| 상태 코드 | 오류 코드 | 발생 조건 |
|---|---|---|
| 404 | `not_found` | 대상이 없거나 다른 회원의 기록임 (본문에 넣은 ID도 확인한다) |

**처리 규칙**

- 활동 횟수는 늘지 않는다. 게시물의 활동일은 그대로 둔다.

#### 5.5.16 게시물의 활동 연결 해제 (API-039)

게시물과 활동의 연결을 푼다.

| 항목 | 내용 |
|---|---|
| 요청 | `DELETE /api/v1/pets/{pet_id}/feed-posts/{post_id}/activity` |
| 권한 · 우선순위 | OWNER · P1 |
| 요구사항 | FR-040(P1) |
| 사용 화면 | SCR-04 |

**경로 변수**: `pet_id` (반려동물 ID), `post_id` (피드 게시물 ID)

**응답**: `204` 본문 없음

**처리 규칙**

- 게시물과 활동은 모두 남는다.

#### 5.5.17 피드 자연어 검색 (API-040)

"작년 여름 바다 사진" 같은 문장으로 게시물을 찾는다.

| 항목 | 내용 |
|---|---|
| 요청 | `POST /api/v1/pets/{pet_id}/feed-searches` |
| 권한 · 우선순위 | OWNER · P1 |
| 요구사항 | FR-041(P1) |
| 사용 화면 | SCR-04 |

**경로 변수**: `pet_id` (반려동물 ID)

**Request Body**

| 필드명 | 타입 | 필수 | 제약 조건 | 설명 |
|---|---|---|---|---|
| `query` | string | N | 1~200자. conditions가 없으면 필수 | 찾을 내용 |
| `conditions` | object (피드 검색 조건, 6.6) | N | query가 없으면 필수 | 조건을 하나씩 뺀 뒤 다시 찾을 때 보내는 값 |
| `limit` | integer | N | 1~100 | 개수 |
| `cursor` | string | N | 직전 응답의 next_cursor | 다음 페이지 위치 |

```json
{
  "query": "작년 여름 바다 사진",
  "conditions": {
    "date_from": "2025-06-01",
    "date_to": "2025-08-31",
    "activity_types": [
      "walk"
    ],
    "tags": [],
    "keywords": [
      "바다"
    ]
  },
  "limit": 20,
  "cursor": null
}
```

**응답**: `200` 피드 검색 결과 (6.41)

```json
{
  "conditions": {
    "date_from": "2025-06-01",
    "date_to": "2025-08-31",
    "activity_types": [
      "walk"
    ],
    "tags": [],
    "keywords": [
      "바다"
    ]
  },
  "items": [
    {
      "id": "0193a1b2-0060-7000-8000-000000000060",
      "content": "초코랑 공원에서 산책했어",
      "photos": [
        {
          "id": "0193a1b2-0061-7000-8000-000000000061",
          "post_id": "0193a1b2-0060-7000-8000-000000000060",
          "position": 1,
          "image_url": "/api/v1/pets/0193a1b2-0001-7000-8000-000000000001/photos/0193a1b2-0061-7000-8000-000000000061/image",
          "thumbnail_url": "/api/v1/pets/0193a1b2-0001-7000-8000-000000000001/photos/0193a1b2-0061-7000-8000-000000000061/image?size=thumbnail",
          "width": 2048,
          "height": 1536,
          "comment": "첫눈 오는 날 산책",
          "taken_on": null,
          "taken_source": null,
          "posted_at": "2026-12-18T01:00:00Z",
          "review_status": "passed",
          "review_reason": null
        }
      ],
      "tags": [
        "공원"
      ],
      "activity_date": "2026-12-18",
      "activity_date_source": "posting_default",
      "posted_at": "2026-12-18T01:00:00Z",
      "activity": {
        "type": "activity",
        "id": "0193a1b2-0051-7000-8000-000000000051",
        "date": "2026-12-18"
      }
    }
  ],
  "next_cursor": null
}
```

**이 API의 오류**

| 상태 코드 | 오류 코드 | 발생 조건 |
|---|---|---|
| 503 | `ai_unavailable` | AI 서비스 장애 또는 비용 한도 도달 |
| 504 | `ai_timeout` | AI 응답 시간 초과 |

**처리 규칙**

- 저장된 날짜, 글, 사진 설명, 태그, 연결된 활동으로만 찾는다. 사진을 다시 분석하지 않는다.
- `conditions`로 다시 찾을 때는 AI를 호출하지 않는다.
- 대화에서 이어서 찾기(FR-027)는 메시지 보내기 API가 처리한다.
- 검색어가 주소와 접속 기록에 남지 않도록 GET이 아닌 POST를 쓴다.

### 5.6 건강관리

#### 5.6.1 건강 프로필 조회 (API-041)

중성화, 알레르기, 기존 질환을 조회한다.

| 항목 | 내용 |
|---|---|
| 요청 | `GET /api/v1/pets/{pet_id}/health-profile` |
| 권한 · 우선순위 | OWNER · P0 |
| 요구사항 | FR-049 |
| 사용 화면 | SCR-07 |

**경로 변수**: `pet_id` (반려동물 ID)

**응답**: `200` 건강 프로필 (6.21)

```json
{
  "is_neutered": true,
  "allergy_status": null,
  "allergy_note": null,
  "condition_status": "none",
  "condition_note": null
}
```

**처리 규칙**

- 저장한 적이 없으면 404가 아니라 모든 값을 null로 준다.

#### 5.6.2 건강 프로필 저장 (API-042)

건강 프로필 전체를 저장한다.

| 항목 | 내용 |
|---|---|
| 요청 | `PUT /api/v1/pets/{pet_id}/health-profile` |
| 권한 · 우선순위 | OWNER · P0 |
| 요구사항 | FR-049, NFR-018 |
| 사용 화면 | SCR-07 |

**경로 변수**: `pet_id` (반려동물 ID)

**Request Body**

| 필드명 | 타입 | 필수 | 제약 조건 | 설명 |
|---|---|---|---|---|
| `is_neutered` | boolean | N | null은 미기록 | 중성화 여부 |
| `allergy_status` | string | N | null은 미기록 | 알레르기 상태. 값: `none`, `exists` |
| `allergy_note` | string | N | 최대 200자. exists일 때만 필수 | 알레르기 내용 |
| `condition_status` | string | N | null은 미기록 | 기존 질환 상태. 값: `none`, `exists` |
| `condition_note` | string | N | 최대 200자. exists일 때만 필수 | 기존 질환 내용 |

```json
{
  "is_neutered": true,
  "allergy_status": "exists",
  "allergy_note": "닭고기",
  "condition_status": "none",
  "condition_note": null
}
```

**응답**: `200` 건강 프로필 (6.21). 예시는 5.6.1 참조

**처리 규칙**

- 보내지 않은 필드는 미기록(null)으로 저장한다.

#### 5.6.3 몸무게 조회 (API-043)

몸무게를 측정일 순으로 조회한다. 표와 그래프에 함께 쓴다.

| 항목 | 내용 |
|---|---|
| 요청 | `GET /api/v1/pets/{pet_id}/weights` |
| 권한 · 우선순위 | OWNER · P0 |
| 요구사항 | FR-050, FR-051 |
| 사용 화면 | SCR-07 |

**경로 변수**: `pet_id` (반려동물 ID)

**Query Parameter**

| 이름 | 타입 | 필수 | 제약 조건 | 설명 |
|---|---|---|---|---|
| `date_from` | string (date) | N | - | 시작일 |
| `date_to` | string (date) | N | date_from과 같거나 이후 | 종료일 |

**응답**: `200` 몸무게 (6.22) 목록

```json
{
  "items": [
    {
      "id": "0193a1b2-0072-7000-8000-000000000072",
      "measured_on": "2026-12-18",
      "weight_kg": 4.2,
      "source": "chat",
      "medical_visit_id": null
    }
  ],
  "next_cursor": null
}
```

**처리 규칙**

- 하루 1건이므로 나눠 받지 않고 한 번에 준다. `next_cursor`는 항상 null이다.
- 빈 날짜를 채우거나 정상·이상을 판정하지 않는다.

#### 5.6.4 몸무게 수정 (API-044)

측정일이나 값을 고친다.

| 항목 | 내용 |
|---|---|
| 요청 | `PATCH /api/v1/pets/{pet_id}/weights/{weight_id}` |
| 권한 · 우선순위 | OWNER · P0 |
| 요구사항 | FR-050 |
| 사용 화면 | SCR-03, SCR-07 |

**경로 변수**: `pet_id` (반려동물 ID), `weight_id` (몸무게 기록 ID)

**Request Body**

| 필드명 | 타입 | 필수 | 제약 조건 | 설명 |
|---|---|---|---|---|
| `measured_on` | string (date) | N | 오늘까지 | 측정일 |
| `weight_kg` | number | N | 0 초과 150 이하, 소수 2자리 | 몸무게(kg) |

```json
{
  "measured_on": "2026-12-17",
  "weight_kg": 4.3
}
```

**응답**: `200` 몸무게 (6.22)

```json
{
  "id": "0193a1b2-0072-7000-8000-000000000072",
  "measured_on": "2026-12-18",
  "weight_kg": 4.2,
  "source": "chat",
  "medical_visit_id": null
}
```

**이 API의 오류**

| 상태 코드 | 오류 코드 | 발생 조건 |
|---|---|---|
| 409 | `weight_date_conflict` | 옮기려는 날짜에 다른 몸무게 기록이 있음 |

**처리 규칙**

- 옮기려는 날짜에 다른 기록이 있으면 덮어쓰지 않고 거절한다.

#### 5.6.5 몸무게 삭제 (API-045)

몸무게 기록을 삭제한다.

| 항목 | 내용 |
|---|---|
| 요청 | `DELETE /api/v1/pets/{pet_id}/weights/{weight_id}` |
| 권한 · 우선순위 | OWNER · P0 |
| 요구사항 | FR-050 |
| 사용 화면 | SCR-03, SCR-07 |

**경로 변수**: `pet_id` (반려동물 ID), `weight_id` (몸무게 기록 ID)

**응답**: `204` 본문 없음

#### 5.6.6 건강 메모 조회 (API-046)

건강 메모를 최신순으로 조회한다.

| 항목 | 내용 |
|---|---|
| 요청 | `GET /api/v1/pets/{pet_id}/health-notes` |
| 권한 · 우선순위 | OWNER · P0 |
| 요구사항 | FR-053 |
| 사용 화면 | SCR-07 |

**경로 변수**: `pet_id` (반려동물 ID)

**Query Parameter**

| 이름 | 타입 | 필수 | 제약 조건 | 설명 |
|---|---|---|---|---|
| `limit` | integer | N | 1~100, 기본 20 | 한 번에 받을 개수 |
| `cursor` | string | N | 직전 응답의 next_cursor | 다음 페이지 위치 |

**응답**: `200` 건강 메모 (6.23) 목록

```json
{
  "items": [
    {
      "id": "0193a1b2-0074-7000-8000-000000000074",
      "noted_on": "2026-12-18",
      "note_type": "symptom",
      "content": "산책 후 기침을 두 번 했어요.",
      "medical_visit_id": null
    }
  ],
  "next_cursor": null
}
```

#### 5.6.7 건강 메모 수정 (API-047)

건강 메모를 고치거나 진료 기록과 연결한다.

| 항목 | 내용 |
|---|---|
| 요청 | `PATCH /api/v1/pets/{pet_id}/health-notes/{health_note_id}` |
| 권한 · 우선순위 | OWNER · P0 |
| 요구사항 | FR-053 |
| 사용 화면 | SCR-03, SCR-07 |

**경로 변수**: `pet_id` (반려동물 ID), `health_note_id` (건강 메모 ID)

**Request Body**

| 필드명 | 타입 | 필수 | 제약 조건 | 설명 |
|---|---|---|---|---|
| `noted_on` | string (date) | N | 오늘까지 | 기록일 |
| `note_type` | string | N | - | 메모 유형. 값: `symptom`, `medication`, `other` |
| `content` | string | N | 1~2,000자 | 내용 |
| `medical_visit_id` | string (uuid) | N | 같은 반려동물의 진료 기록, null이면 연결 해제 | 연결할 진료 기록 |

```json
{
  "noted_on": "2026-12-17",
  "note_type": "symptom",
  "content": "기침을 한 번 했어요.",
  "medical_visit_id": "0193a1b2-0071-7000-8000-000000000071"
}
```

**응답**: `200` 건강 메모 (6.23)

```json
{
  "id": "0193a1b2-0074-7000-8000-000000000074",
  "noted_on": "2026-12-18",
  "note_type": "symptom",
  "content": "산책 후 기침을 두 번 했어요.",
  "medical_visit_id": null
}
```

**이 API의 오류**

| 상태 코드 | 오류 코드 | 발생 조건 |
|---|---|---|
| 404 | `not_found` | 대상이 없거나 다른 회원의 기록임 (본문에 넣은 ID도 확인한다) |

**처리 규칙**

- 진료 기록과 연결해도 병원 방문 횟수는 늘지 않는다.

#### 5.6.8 건강 메모 삭제 (API-048)

건강 메모를 삭제한다.

| 항목 | 내용 |
|---|---|
| 요청 | `DELETE /api/v1/pets/{pet_id}/health-notes/{health_note_id}` |
| 권한 · 우선순위 | OWNER · P0 |
| 요구사항 | FR-053 |
| 사용 화면 | SCR-03, SCR-07 |

**경로 변수**: `pet_id` (반려동물 ID), `health_note_id` (건강 메모 ID)

**응답**: `204` 본문 없음

#### 5.6.9 진료 기록 조회 (API-049)

승인한 진료 기록을 최신순으로 조회한다.

| 항목 | 내용 |
|---|---|
| 요청 | `GET /api/v1/pets/{pet_id}/medical-visits` |
| 권한 · 우선순위 | OWNER · P0 |
| 요구사항 | FR-052, FR-057 |
| 사용 화면 | SCR-07 |

**경로 변수**: `pet_id` (반려동물 ID)

**Query Parameter**

| 이름 | 타입 | 필수 | 제약 조건 | 설명 |
|---|---|---|---|---|
| `limit` | integer | N | 1~100, 기본 20 | 한 번에 받을 개수 |
| `cursor` | string | N | 직전 응답의 next_cursor | 다음 페이지 위치 |

**응답**: `200` 진료 기록 (6.25) 목록

```json
{
  "items": [
    {
      "id": "0193a1b2-0071-7000-8000-000000000071",
      "activity": {
        "type": "activity",
        "id": "0193a1b2-0053-7000-8000-000000000053",
        "date": "2026-11-15"
      },
      "visited_on": "2026-11-15",
      "hospital_name": "튼튼동물병원",
      "visit_type": "vaccination",
      "summary": "종합백신 2차 접종",
      "items": [
        {
          "category": "vaccination",
          "name": "DHPPL 2차",
          "value": null,
          "unit": null,
          "note": null
        }
      ],
      "document_type": "diagnosis",
      "entry_method": "extracted",
      "approved_at": "2026-12-18T01:00:00Z"
    }
  ],
  "next_cursor": null
}
```

#### 5.6.10 진료 기록 수정 (API-050)

진료 기록을 고친다.

| 항목 | 내용 |
|---|---|
| 요청 | `PATCH /api/v1/pets/{pet_id}/medical-visits/{medical_visit_id}` |
| 권한 · 우선순위 | OWNER · P0 |
| 요구사항 | FR-052, NFR-014 |
| 사용 화면 | SCR-07 |

**경로 변수**: `pet_id` (반려동물 ID), `medical_visit_id` (진료 기록 ID)

**Request Body**

| 필드명 | 타입 | 필수 | 제약 조건 | 설명 |
|---|---|---|---|---|
| `visited_on` | string (date) | N | 오늘까지 | 진료일 |
| `hospital_name` | string | N | 최대 100자, null은 미기록 | 병원 이름 |
| `visit_type` | string | N | - | 진료 구분. 값: `consultation`, `test`, `prescription`, `vaccination` |
| `summary` | string | N | 1~500자 | 진료 요약 |
| `items` | object (진료 세부 항목, 6.24) 배열 | N | 최대 50개 | 세부 항목 |

```json
{
  "visited_on": "2026-11-15",
  "hospital_name": "튼튼동물병원",
  "visit_type": "vaccination",
  "summary": "종합백신 2차 접종",
  "items": [
    {
      "category": "vaccination",
      "name": "DHPPL 2차",
      "value": null,
      "unit": null,
      "note": null
    }
  ]
}
```

**응답**: `200` 진료 기록 (6.25)

```json
{
  "id": "0193a1b2-0071-7000-8000-000000000071",
  "activity": {
    "type": "activity",
    "id": "0193a1b2-0053-7000-8000-000000000053",
    "date": "2026-11-15"
  },
  "visited_on": "2026-11-15",
  "hospital_name": "튼튼동물병원",
  "visit_type": "vaccination",
  "summary": "종합백신 2차 접종",
  "items": [
    {
      "category": "vaccination",
      "name": "DHPPL 2차",
      "value": null,
      "unit": null,
      "note": null
    }
  ],
  "document_type": "diagnosis",
  "entry_method": "extracted",
  "approved_at": "2026-12-18T01:00:00Z"
}
```

**처리 규칙**

- 보낸 필드만 바꾼다. 세부 항목은 보낸 목록으로 통째로 바꾼다.
- 진료일을 바꿔도 연결된 병원 활동의 날짜는 바꾸지 않는다. 활동은 '활동 수정'으로 바꾼다.

#### 5.6.11 진료 기록 삭제 (API-051)

진료 기록을 삭제한다.

| 항목 | 내용 |
|---|---|
| 요청 | `DELETE /api/v1/pets/{pet_id}/medical-visits/{medical_visit_id}` |
| 권한 · 우선순위 | OWNER · P0 |
| 요구사항 | FR-052, FR-057 |
| 사용 화면 | SCR-07 |

**경로 변수**: `pet_id` (반려동물 ID), `medical_visit_id` (진료 기록 ID)

**Query Parameter**

| 이름 | 타입 | 필수 | 제약 조건 | 설명 |
|---|---|---|---|---|
| `delete_activity` | boolean | N | 연결된 병원 활동이 있으면 필수 | 병원 활동도 함께 지울지 |

**응답**: `204` 본문 없음

**이 API의 오류**

| 상태 코드 | 오류 코드 | 발생 조건 |
|---|---|---|
| 409 | `activity_delete_choice_required` | 연결된 활동도 지울지 정해야 함 |

**처리 규칙**

- 연결된 건강 메모와 몸무게는 남고 연결만 풀린다.
- 병원 활동이 연결돼 있는데 `delete_activity`가 없으면 아무것도 지우지 않고 `activity_delete_choice_required`를 준다.
- true이면 활동도 지워 병원 방문 횟수가 1회 줄고, false이면 횟수는 그대로이다. 같은 활동에 다른 진료 기록이 남아 있으면 활동은 지우지 않는다.

#### 5.6.12 진료 문서 올리기 (API-052)

진단서·검사결과지·처방전 이미지를 올려 읽기를 시작한다.

| 항목 | 내용 |
|---|---|
| 요청 | `POST /api/v1/pets/{pet_id}/medical-documents` |
| 권한 · 우선순위 | OWNER · P0 |
| 요구사항 | FR-021, FR-023, FR-048, FR-055, NFR-007, NFR-008 |
| 사용 화면 | SCR-03 |
| 중복 방지 | `Idempotency-Key` 헤더 필수 |

**경로 변수**: `pet_id` (반려동물 ID)

**Request Body** (`multipart/form-data`)

| 필드명 | 타입 | 필수 | 제약 조건 | 설명 |
|---|---|---|---|---|
| `file` | file | Y | JPEG·PNG·WebP, 최대 10MB | 문서 이미지 1장 |
| `conversation_id` | string (uuid) | Y | 내 대화 | 문서를 보낸 대화 |
| `consent` | boolean | Y | true만 허용 | 가린 이미지를 외부 AI로 보내는 데 동의 |

**응답**: `202` 진료 문서 처리 (6.27)

```json
{
  "id": "0193a1b2-0075-7000-8000-000000000075",
  "status": "review",
  "masked_count": 2,
  "unresolved_labels": [],
  "draft": {
    "visited_on": "2026-11-15",
    "hospital_name": null,
    "visit_type": "vaccination",
    "summary": "종합백신 2차 접종",
    "items": [
      {
        "category": "vaccination",
        "name": "DHPPL 2차",
        "value": null,
        "unit": null,
        "note": null
      }
    ],
    "document_type": "diagnosis",
    "weight_kg": 4.1,
    "uncertain": [
      "hospital_name"
    ]
  },
  "duplicate_visits": [],
  "same_visit_activities": [],
  "medical_visit_id": null,
  "error_code": null,
  "expires_at": "2026-12-18T02:00:00Z"
}
```

**이 API의 오류**

| 상태 코드 | 오류 코드 | 발생 조건 |
|---|---|---|
| 400 | `consent_required` | 외부 AI 전송에 동의하지 않음 |
| 413 | `file_too_large` | 파일 크기 초과 |
| 415 | `unsupported_file_type` | 지원하지 않는 파일 형식 |

**처리 규칙**

- 올리기 전에 화면에서 미리보기를 보여주고 자르기, 직접 가리기, 다시 찍기를 할 수 있게 한다. 이 작업은 브라우저에서 끝내고 고친 이미지만 올린다.
- 무엇을 외부로 보내는지 알려주고 동의를 받는다. 동의하지 않으면 '진료 기록 직접 입력'으로 안내한다.
- 응답은 바로 주고 읽기는 백그라운드로 처리한다. 프론트엔드는 '진료 문서 처리 조회'를 2초마다 호출한다.
- 대화에는 '진료 문서를 보냈어요'라는 메시지만 남기고 이미지와 원문은 남기지 않는다.
- 순서는 서버 안에서 개인정보 찾아 가리기 → 가린 이미지를 외부 AI로 보내 항목 추출 → 보호자 검토이다. 원본 이미지는 외부로 보내지 않는다.
- 개인정보가 남았을 위험이 있으면 동의했더라도 보내지 않고 needs_confirmation에서 멈춘다.
- 원본과 가린 이미지는 초안이 만들어지면 지우고, 처리가 멈춰도 늦어도 1시간 안에 지운다.

#### 5.6.13 진료 문서 처리 조회 (API-053)

처리 상태와 초안을 조회한다.

| 항목 | 내용 |
|---|---|
| 요청 | `GET /api/v1/pets/{pet_id}/medical-documents/{document_id}` |
| 권한 · 우선순위 | OWNER · P0 |
| 요구사항 | FR-021, FR-048, FR-054 |
| 사용 화면 | SCR-03 |

**경로 변수**: `pet_id` (반려동물 ID), `document_id` (진료 문서 처리 ID)

**응답**: `200` 진료 문서 처리 (6.27). 예시는 5.6.12 참조

**처리 규칙**

- completed, cancelled, failed, expired이면 조회를 멈춘다. 이때 `draft`는 null이다.
- 읽지 못한 값은 추측해 채우지 않고 null로 두며 `uncertain`에 필드 이름을 적는다.

#### 5.6.14 개인정보 확인 후 계속 (API-054)

남은 개인정보를 더 가리고 다시 검사한다.

| 항목 | 내용 |
|---|---|
| 요청 | `POST /api/v1/pets/{pet_id}/medical-documents/{document_id}/masking-confirmation` |
| 권한 · 우선순위 | OWNER · P0 |
| 요구사항 | FR-048, NFR-007, NFR-008 |
| 사용 화면 | SCR-03 |

**경로 변수**: `pet_id` (반려동물 ID), `document_id` (진료 문서 처리 ID)

**Request Body** (`multipart/form-data`)

| 필드명 | 타입 | 필수 | 제약 조건 | 설명 |
|---|---|---|---|---|
| `file` | file | N | JPEG·PNG·WebP, 최대 10MB | 보호자가 다시 가리거나 찍은 이미지. 없으면 `unresolved_labels` 부분을 서버가 가린다 |

**응답**: `202` 진료 문서 처리 (6.27). 예시는 5.6.12 참조

**이 API의 오류**

| 상태 코드 | 오류 코드 | 발생 조건 |
|---|---|---|
| 409 | `invalid_status` | 현재 상태에서 할 수 없는 작업 |
| 413 | `file_too_large` | 파일 크기 초과 |
| 415 | `unsupported_file_type` | 지원하지 않는 파일 형식 |

**처리 규칙**

- needs_confirmation일 때만 쓸 수 있다. 새 이미지를 올리면 이전 이미지는 바로 지운다.
- 다시 검사해도 위험이 남으면 needs_confirmation에 머문다. 가리지 않고 보내는 방법은 제공하지 않는다.
- 더 가리기 어려우면 '진료 기록 직접 입력'으로 저장한다.

#### 5.6.15 진료 문서 승인 (API-055)

보호자가 확인·수정한 값을 진료 기록으로 저장하고 병원 방문 1회로 반영한다.

| 항목 | 내용 |
|---|---|
| 요청 | `POST /api/v1/pets/{pet_id}/medical-documents/{document_id}/approval` |
| 권한 · 우선순위 | OWNER · P0 |
| 요구사항 | FR-052, FR-054, FR-055, NFR-003, NFR-017, FR-057 |
| 사용 화면 | SCR-03 |
| 중복 방지 | `Idempotency-Key` 헤더 필수 |

**경로 변수**: `pet_id` (반려동물 ID), `document_id` (진료 문서 처리 ID)

**Request Body**

| 필드명 | 타입 | 필수 | 제약 조건 | 설명 |
|---|---|---|---|---|
| `visited_on` | string (date) | Y | 오늘까지 | 진료일 |
| `hospital_name` | string | N | 최대 100자, null은 미기록 | 병원 이름 |
| `visit_type` | string | Y | - | 진료 구분. 값: `consultation`, `test`, `prescription`, `vaccination` |
| `summary` | string | Y | 1~500자 | 진료 요약 |
| `items` | object (진료 세부 항목, 6.24) 배열 | N | 최대 50개 | 세부 항목 |
| `document_type` | string | Y | - | 문서 종류. 값: `diagnosis`, `test_result`, `prescription`, `other` |
| `weight_kg` | number | N | 0 초과 150 이하 | 문서에 적힌 몸무게 |
| `acknowledge_duplicate` | boolean | N | 중복이 있을 때 true 필수 | 중복을 확인했는지 |
| `visit_choice` | string | N | `same_visit_activities`가 있으면 필수 | 기존 활동과 같은 방문인지. 값: `same_visit`, `new_visit` |
| `activity_id` | string (uuid) | N | same_visit이면 필수, 같은 날의 병원 활동 | 연결할 활동 |

```json
{
  "visited_on": "2026-11-15",
  "hospital_name": "튼튼동물병원",
  "visit_type": "vaccination",
  "summary": "종합백신 2차 접종",
  "items": [
    {
      "category": "vaccination",
      "name": "DHPPL 2차",
      "value": null,
      "unit": null,
      "note": null
    }
  ],
  "document_type": "diagnosis",
  "weight_kg": 4.1,
  "acknowledge_duplicate": false,
  "visit_choice": "same_visit",
  "activity_id": "0193a1b2-0053-7000-8000-000000000053"
}
```

**응답**: `201` 진료 기록 (6.25). 예시는 5.6.10 참조

**이 API의 오류**

| 상태 코드 | 오류 코드 | 발생 조건 |
|---|---|---|
| 404 | `not_found` | 대상이 없거나 다른 회원의 기록임 (본문에 넣은 ID도 확인한다) |
| 409 | `duplicate_visit` | 같은 날·같은 병원 진료 기록이 있음 |
| 409 | `same_visit_choice_required` | 같은 방문으로 보이는 병원 활동이 있는데 선택하지 않음 |
| 409 | `invalid_status` | 현재 상태에서 할 수 없는 작업 |

**처리 규칙**

- review 상태일 때만 쓸 수 있다.
- 초안이 아니라 요청에 담긴 값을 저장한다. 비워 둔 값은 '미기록'으로 남긴다.
- 같은 날·같은 병원 기록이 있는데 `acknowledge_duplicate`가 true가 아니면 `duplicate_visit`을 준다.
- 몸무게가 있으면 진료일의 몸무게로도 저장한다. 그날 기록이 이미 있으면 바꾼다.
- `same_visit`이면 고른 활동에 연결하므로 병원 방문 횟수는 그대로이다. `new_visit`이거나 후보가 없으면 진료일의 병원 활동을 1건 만들어 횟수가 1회 늘어난다.
- 후보가 있는데 고르지 않으면 자동으로 합치지 않고 `same_visit_choice_required`를 준다.
- 진료 기록과 활동은 한 트랜잭션으로 저장한다. 재시도해도 활동은 늘지 않는다.
- 저장한 뒤 초안을 지우고 대화에 `saved` 카드를 남긴다.

#### 5.6.16 진료 문서 취소 (API-056)

저장하지 않고 처리를 끝낸다.

| 항목 | 내용 |
|---|---|
| 요청 | `DELETE /api/v1/pets/{pet_id}/medical-documents/{document_id}` |
| 권한 · 우선순위 | OWNER · P0 |
| 요구사항 | FR-021, FR-023, NFR-007 |
| 사용 화면 | SCR-03 |

**경로 변수**: `pet_id` (반려동물 ID), `document_id` (진료 문서 처리 ID)

**응답**: `204` 본문 없음

**이 API의 오류**

| 상태 코드 | 오류 코드 | 발생 조건 |
|---|---|---|
| 409 | `invalid_status` | 현재 상태에서 할 수 없는 작업 |

**처리 규칙**

- 원본과 초안을 즉시 지운다. 이미 승인한 문서는 취소할 수 없다.

#### 5.6.17 진료 기록 직접 입력 (API-095)

문서를 외부로 보내지 않고 보호자가 진료 내용을 직접 입력해 저장한다.

| 항목 | 내용 |
|---|---|
| 요청 | `POST /api/v1/pets/{pet_id}/medical-visits` |
| 권한 · 우선순위 | OWNER · P0 |
| 요구사항 | FR-048, FR-052, FR-054, FR-057, NFR-007, NFR-014 |
| 사용 화면 | SCR-03, SCR-07 |
| 중복 방지 | `Idempotency-Key` 헤더 필수 |

**경로 변수**: `pet_id` (반려동물 ID)

**Request Body**

| 필드명 | 타입 | 필수 | 제약 조건 | 설명 |
|---|---|---|---|---|
| `visited_on` | string (date) | Y | 오늘까지 | 진료일 |
| `hospital_name` | string | N | 최대 100자, null은 미기록 | 병원 이름 |
| `visit_type` | string | Y | - | 진료 구분. 값: `consultation`, `test`, `prescription`, `vaccination` |
| `summary` | string | Y | 1~500자 | 진료 요약 |
| `items` | object (진료 세부 항목, 6.24) 배열 | N | 최대 50개 | 세부 항목 |
| `document_type` | string | Y | - | 문서 종류. 값: `diagnosis`, `test_result`, `prescription`, `other` |
| `weight_kg` | number | N | 0 초과 150 이하 | 문서에 적힌 몸무게 |
| `acknowledge_duplicate` | boolean | N | 중복이 있을 때 true 필수 | 중복을 확인했는지 |
| `visit_choice` | string | N | `same_visit_activities`가 있으면 필수 | 기존 활동과 같은 방문인지. 값: `same_visit`, `new_visit` |
| `activity_id` | string (uuid) | N | same_visit이면 필수, 같은 날의 병원 활동 | 연결할 활동 |
| `document_id` | string (uuid) | N | 처리 중인 내 문서 | 보류된 문서에서 넘어왔을 때 |

```json
{
  "visited_on": "2026-11-15",
  "hospital_name": "튼튼동물병원",
  "visit_type": "vaccination",
  "summary": "종합백신 2차 접종",
  "items": [
    {
      "category": "vaccination",
      "name": "DHPPL 2차",
      "value": null,
      "unit": null,
      "note": null
    }
  ],
  "document_type": "diagnosis",
  "weight_kg": 4.1,
  "acknowledge_duplicate": false,
  "visit_choice": "same_visit",
  "activity_id": "0193a1b2-0053-7000-8000-000000000053",
  "document_id": "0193a1b2-0075-7000-8000-000000000075"
}
```

**응답**: `201` 진료 기록 (6.25). 예시는 5.6.10 참조

**이 API의 오류**

| 상태 코드 | 오류 코드 | 발생 조건 |
|---|---|---|
| 404 | `not_found` | 대상이 없거나 다른 회원의 기록임 (본문에 넣은 ID도 확인한다) |
| 409 | `duplicate_visit` | 같은 날·같은 병원 진료 기록이 있음 |
| 409 | `same_visit_choice_required` | 같은 방문으로 보이는 병원 활동이 있는데 선택하지 않음 |
| 409 | `invalid_status` | 현재 상태에서 할 수 없는 작업 |

**처리 규칙**

- 외부 AI를 호출하지 않는다. `entry_method`는 manual이 된다.
- 중복 확인, 같은 방문 선택, 방문 횟수 반영은 '진료 문서 승인'과 같다. 같은 날 병원 활동이 있는데 고르지 않으면 `same_visit_choice_required`를 주고 `details`에 후보 활동 ID를 담는다.
- `document_id`를 보내면 그 문서의 이미지를 지우고 처리를 끝낸다.

#### 5.6.18 건강기록 PDF 만들기 (API-057)

기간 안의 건강기록을 PDF로 내려받는다.

| 항목 | 내용 |
|---|---|
| 요청 | `GET /api/v1/pets/{pet_id}/health-report` |
| 권한 · 우선순위 | OWNER · P0 |
| 요구사항 | FR-056, NFR-018 |
| 사용 화면 | SCR-07 |

**경로 변수**: `pet_id` (반려동물 ID)

**Query Parameter**

| 이름 | 타입 | 필수 | 제약 조건 | 설명 |
|---|---|---|---|---|
| `date_from` | string (date) | Y | - | 시작일 |
| `date_to` | string (date) | Y | date_from부터 오늘까지 | 종료일 |

**응답**: `200` `application/pdf` 파일

**이 API의 오류**

| 상태 코드 | 오류 코드 | 발생 조건 |
|---|---|---|
| 400 | `no_health_records` | 고른 기간에 건강기록이 없음 |

**처리 규칙**

- 반려동물 기본 정보, 진료 기록, 몸무게, 건강 메모를 담는다. 몸무게가 2건 이상이면 그래프를 넣는다.
- 진단서 원본과 추정한 진단은 넣지 않는다. 만든 파일은 서버에 저장하지 않는다.

### 5.7 일정·통계

#### 5.7.1 월 캘린더 조회 (API-070)

한 달의 활동과 일정을 조회한다.

| 항목 | 내용 |
|---|---|
| 요청 | `GET /api/v1/pets/{pet_id}/calendar` |
| 권한 · 우선순위 | OWNER · P0 |
| 요구사항 | FR-064, FR-065, FR-068 |
| 사용 화면 | SCR-08 |

**경로 변수**: `pet_id` (반려동물 ID)

**Query Parameter**

| 이름 | 타입 | 필수 | 제약 조건 | 설명 |
|---|---|---|---|---|
| `month` | string | Y | YYYY-MM | 조회할 달 |

**응답**: `200` 월 캘린더 (6.35)

```json
{
  "month": "2026-12",
  "days": [
    {
      "date": "2026-12-18",
      "activities": [
        {
          "id": "0193a1b2-0051-7000-8000-000000000051",
          "activity_type": "walk",
          "title": "공원 산책",
          "description": null,
          "occurred_on": "2026-12-18",
          "date_source": "posting_default",
          "time_of_day": null,
          "occurred_time": null,
          "posted_at": "2026-12-18T01:00:00Z",
          "input_source": "text",
          "feed_posts": [
            {
              "type": "feed_post",
              "id": "0193a1b2-0060-7000-8000-000000000060",
              "date": "2026-12-18"
            }
          ]
        }
      ],
      "occurrences": []
    }
  ]
}
```

#### 5.7.2 일정 목록 조회 (API-089)

등록한 일정을 일람으로 조회한다. 반복 일정은 회차가 아니라 1건으로 준다.

| 항목 | 내용 |
|---|---|
| 요청 | `GET /api/v1/pets/{pet_id}/schedules` |
| 권한 · 우선순위 | OWNER · P0 |
| 요구사항 | FR-065, FR-066 |
| 사용 화면 | SCR-08 |

**경로 변수**: `pet_id` (반려동물 ID)

**Query Parameter**

| 이름 | 타입 | 필수 | 제약 조건 | 설명 |
|---|---|---|---|---|
| `kind` | string | N | 없으면 모두 | 일반 또는 반복 일정만 볼 때. 값: `single`, `recurring` |
| `limit` | integer | N | 1~100, 기본 20 | 한 번에 받을 개수 |
| `cursor` | string | N | 직전 응답의 next_cursor | 다음 페이지 위치 |

**응답**: `200` 일정 (6.33) 목록

```json
{
  "items": [
    {
      "id": "0193a1b2-0101-7000-8000-000000000101",
      "title": "심장사상충 예방약",
      "schedule_type": "medication",
      "starts_on": "2027-01-10",
      "start_time": "20:00",
      "rrule": "FREQ=MONTHLY;BYMONTHDAY=10",
      "ends_on": null,
      "recurrence_text": "매월 10일",
      "next_occurs_on": "2027-01-10"
    }
  ],
  "next_cursor": null
}
```

**처리 규칙**

- 다음 예정 날짜가 가까운 순서이며, 끝난 일정은 뒤에 준다.

#### 5.7.3 일정 회차 수정 (API-071)

이번 회차의 날짜·시각·제목·상태·연결 활동을 고친다.

| 항목 | 내용 |
|---|---|
| 요청 | `PATCH /api/v1/pets/{pet_id}/occurrences/{occurrence_id}` |
| 권한 · 우선순위 | OWNER · P0 |
| 요구사항 | FR-065~067 |
| 사용 화면 | SCR-08 |

**경로 변수**: `pet_id` (반려동물 ID), `occurrence_id` (일정 회차 ID)

**Request Body**

| 필드명 | 타입 | 필수 | 제약 조건 | 설명 |
|---|---|---|---|---|
| `title` | string | N | 1~60자 | 이 회차의 제목 |
| `occurs_on` | string (date) | N | - | 날짜 |
| `start_time` | string (HH:MM) | N | null이면 종일 | 시각 |
| `status` | string | N | - | 회차 상태. 값: `planned`, `done`, `skipped` |
| `activity_id` | string (uuid) | N | done일 때만 가능, null이면 해제 | 연결할 기존 활동 |

```json
{
  "title": "예방약 먹이기",
  "occurs_on": "2027-01-11",
  "start_time": "21:00",
  "status": "done",
  "activity_id": "0193a1b2-0051-7000-8000-000000000051"
}
```

**응답**: `200` 일정 회차 (6.32)

```json
{
  "id": "0193a1b2-0102-7000-8000-000000000102",
  "schedule_id": "0193a1b2-0101-7000-8000-000000000101",
  "title": "심장사상충 예방약",
  "schedule_type": "medication",
  "occurs_on": "2027-01-10",
  "start_time": "20:00",
  "is_recurring": true,
  "recurrence_text": "매월 10일",
  "status": "planned",
  "activity": null,
  "remind_at": "2027-01-09T21:00:00Z"
}
```

**이 API의 오류**

| 상태 코드 | 오류 코드 | 발생 조건 |
|---|---|---|
| 404 | `not_found` | 대상이 없거나 다른 회원의 기록임 (본문에 넣은 ID도 확인한다) |
| 409 | `invalid_status` | 현재 상태에서 할 수 없는 작업 |

**처리 규칙**

- 다른 회차와 반복 규칙은 바뀌지 않는다.
- 완료로 바꿔도 활동을 만들지 않으며 통계가 늘지 않는다.
- 예정이나 건너뜀으로 되돌리면 연결한 활동도 해제한다.
- 날짜를 바꾸면 알림 예정 시각을 그날 오전 6시로 다시 계산한다. 이미 보낸 알림은 정정하거나 다시 보내지 않는다.

#### 5.7.4 일정 회차 삭제 (API-072)

이번 회차만 삭제한다.

| 항목 | 내용 |
|---|---|
| 요청 | `DELETE /api/v1/pets/{pet_id}/occurrences/{occurrence_id}` |
| 권한 · 우선순위 | OWNER · P0 |
| 요구사항 | FR-065, FR-066 |
| 사용 화면 | SCR-08 |

**경로 변수**: `pet_id` (반려동물 ID), `occurrence_id` (일정 회차 ID)

**응답**: `204` 본문 없음

**처리 규칙**

- 반복하지 않는 일정이면 일정 자체를 삭제한다.
- 이미 받은 알림은 남는다.

#### 5.7.5 일정 전체 수정 (API-073)

반복 일정 전체 또는 고른 회차부터 이후를 고친다. 반복 종료도 이 API를 쓴다.

| 항목 | 내용 |
|---|---|
| 요청 | `PATCH /api/v1/pets/{pet_id}/schedules/{schedule_id}` |
| 권한 · 우선순위 | OWNER · P0 |
| 요구사항 | FR-065, FR-066 |
| 사용 화면 | SCR-03, SCR-08 |

**경로 변수**: `pet_id` (반려동물 ID), `schedule_id` (일정 ID)

**Request Body**

| 필드명 | 타입 | 필수 | 제약 조건 | 설명 |
|---|---|---|---|---|
| `title` | string | N | 1~60자 | 제목 |
| `schedule_type` | string | N | - | 일정 카테고리. 값: `vet`, `medication`, `vaccination`, `grooming`, `hygiene`, `walk`, `exercise`, `care`, `training`, `outing`, `other` |
| `start_time` | string (HH:MM) | N | null이면 종일 | 시각 |
| `rrule` | string | N | 최대 200자. 매일·매주·매월·매년과 간격만 지원 | 반복 규칙 |
| `ends_on` | string (date) | N | 시작일 이후, null이면 계속 반복 | 반복 종료일 |
| `apply_from` | string (date) | N | 기본 오늘, 오늘 이후 | 이 날짜의 회차부터 적용 |

```json
{
  "title": "심장사상충 예방약",
  "schedule_type": "medication",
  "start_time": "20:00",
  "rrule": "FREQ=MONTHLY;BYMONTHDAY=10",
  "ends_on": "2027-06-10",
  "apply_from": "2027-01-10"
}
```

**응답**: `200` 일정 (6.33)

```json
{
  "id": "0193a1b2-0101-7000-8000-000000000101",
  "title": "심장사상충 예방약",
  "schedule_type": "medication",
  "starts_on": "2027-01-10",
  "start_time": "20:00",
  "rrule": "FREQ=MONTHLY;BYMONTHDAY=10",
  "ends_on": null,
  "recurrence_text": "매월 10일",
  "next_occurs_on": "2027-01-10"
}
```

**처리 규칙**

- `apply_from` 이후의 예정 회차에만 적용한다. 지난 회차와 완료·건너뜀 회차는 그대로 둔다.
- 반복 규칙을 바꾸면 `apply_from` 이후의 예정 회차를 새로 만든다.
- 반복 종료는 `ends_on`에 마지막 날짜를 넣는다. 그 뒤의 예정 회차를 지우고 지난 회차는 남긴다.
- 지정일이 없는 달은 말일에 실행하고 다음 달에는 원래 지정일로 돌아간다.

#### 5.7.6 일정 전체 삭제 (API-074)

일정과 모든 회차를 삭제한다.

| 항목 | 내용 |
|---|---|
| 요청 | `DELETE /api/v1/pets/{pet_id}/schedules/{schedule_id}` |
| 권한 · 우선순위 | OWNER · P0 |
| 요구사항 | FR-065, NFR-025 |
| 사용 화면 | SCR-03, SCR-08 |

**경로 변수**: `pet_id` (반려동물 ID), `schedule_id` (일정 ID)

**응답**: `204` 본문 없음

**처리 규칙**

- 아직 보내지 않은 알림 메일은 취소한다. 같은 날 다른 일정이 묶여 있으면 이 일정만 빼고 보낸다. 연결했던 활동은 남는다.

#### 5.7.7 활동 통계 조회 (API-075)

주간·월간 산책, 병원, 미용 횟수를 조회한다.

| 항목 | 내용 |
|---|---|
| 요청 | `GET /api/v1/pets/{pet_id}/stats` |
| 권한 · 우선순위 | OWNER · P0 |
| 요구사항 | FR-069, FR-057 |
| 사용 화면 | SCR-09 |

**경로 변수**: `pet_id` (반려동물 ID)

**Query Parameter**

| 이름 | 타입 | 필수 | 제약 조건 | 설명 |
|---|---|---|---|---|
| `period` | string | Y | - | 집계 단위. 값: `week`, `month` |
| `date` | string (date) | N | 기본 오늘 | 이 날짜가 들어 있는 주나 달을 집계 |

**응답**: `200` 활동 통계 (6.37)

```json
{
  "period": "week",
  "start_date": "2026-12-14",
  "end_date": "2026-12-20",
  "has_records": true,
  "counts": {
    "walk": 5,
    "vet": 0,
    "grooming": 1
  },
  "days_without_records": 1,
  "walk_trend": [
    {
      "week_start": "2026-12-14",
      "count": 5
    }
  ]
}
```

**처리 규칙**

- 한 주는 월요일에 시작한다.
- 활동 기록만 센다. 승인한 진료 문서와 직접 입력한 진료 기록은 연결된 병원 활동으로 1회 센다. 승인 전 문서, 일정 완료, 사진, 게시물 수, 기타 활동은 세지 않는다.
- 기간 안에 활동 기록이 하나도 없으면 `has_records`는 false, `counts`는 null이다.

### 5.8 알림

#### 5.8.1 받은 알림 조회 (API-076)

받은 알림을 최신순으로 조회한다.

| 항목 | 내용 |
|---|---|
| 요청 | `GET /api/v1/notifications` |
| 권한 · 우선순위 | USER · P0 |
| 요구사항 | FR-070, FR-071, FR-072(P1) |
| 사용 화면 | SCR-12 |

**Query Parameter**

| 이름 | 타입 | 필수 | 제약 조건 | 설명 |
|---|---|---|---|---|
| `limit` | integer | N | 1~100, 기본 20 | 한 번에 받을 개수 |
| `cursor` | string | N | 직전 응답의 next_cursor | 다음 페이지 위치 |

**응답**: `200` 받은 알림 (6.38) 목록

```json
{
  "items": [
    {
      "id": "0193a1b2-0111-7000-8000-000000000111",
      "notification_type": "schedule",
      "pet_id": "0193a1b2-0001-7000-8000-000000000001",
      "title": "오늘 20:00 심장사상충 예방약",
      "body": "매월 10일에 반복하는 일정이에요.",
      "target": {
        "type": "occurrence",
        "id": "0193a1b2-0102-7000-8000-000000000102",
        "date": "2027-01-10"
      },
      "target_date": "2027-01-10",
      "is_read": false,
      "email_status": "sent",
      "created_at": "2027-01-09T21:00:00Z"
    }
  ],
  "next_cursor": null
}
```

**처리 규칙**

- 반려동물을 등록하지 않은 회원도 조회할 수 있다.
- 30일이 지난 알림은 자동으로 지운다.
- 같은 날 일정 여러 건을 메일 한 통으로 보냈으면 각 알림의 `email_status`가 같다.
- 기념일은 반려동물 화면, 미접속은 홈으로 이동한다. 앨범 완성 알림은 없다. 이동할 화면은 프론트엔드가 `notification_type`으로 정한다.

#### 5.8.2 읽지 않은 알림 수 조회 (API-077)

상단 알림 아이콘의 숫자를 조회한다.

| 항목 | 내용 |
|---|---|
| 요청 | `GET /api/v1/notifications/unread-count` |
| 권한 · 우선순위 | USER · P0 |
| 요구사항 | FR-071, FR-077 |
| 사용 화면 | 공통 |

**응답**: `200` 읽지 않은 알림 수 (6.39)

```json
{
  "count": 2
}
```

**처리 규칙**

- 화면을 옮길 때와 1분마다 조회한다. 실시간 연결은 쓰지 않는다.

#### 5.8.3 알림 읽음 처리 (API-078)

알림 1건을 확인한 것으로 바꾼다.

| 항목 | 내용 |
|---|---|
| 요청 | `PUT /api/v1/notifications/{notification_id}/read` |
| 권한 · 우선순위 | OWNER · P0 |
| 요구사항 | FR-071 |
| 사용 화면 | SCR-12 |

**경로 변수**: `notification_id` (알림 ID)

**응답**: `204` 본문 없음

**처리 규칙**

- 이미 읽은 알림에 다시 호출해도 처음 확인한 시각을 유지한다.

#### 5.8.4 모든 알림 읽음 처리 (API-079)

받은 알림을 모두 확인한 것으로 바꾼다.

| 항목 | 내용 |
|---|---|
| 요청 | `PUT /api/v1/notifications/read` |
| 권한 · 우선순위 | USER · P0 |
| 요구사항 | FR-071 |
| 사용 화면 | SCR-12 |

**응답**: `204` 본문 없음

#### 5.8.5 알림 삭제 (API-090)

받은 알림 1건을 삭제한다.

| 항목 | 내용 |
|---|---|
| 요청 | `DELETE /api/v1/notifications/{notification_id}` |
| 권한 · 우선순위 | OWNER · P0 |
| 요구사항 | FR-071 |
| 사용 화면 | SCR-12 |

**경로 변수**: `notification_id` (알림 ID)

**응답**: `204` 본문 없음

**처리 규칙**

- 원래 일정과 기록은 지워지지 않는다.

#### 5.8.6 모든 알림 삭제 (API-091)

받은 알림을 모두 삭제한다.

| 항목 | 내용 |
|---|---|
| 요청 | `DELETE /api/v1/notifications` |
| 권한 · 우선순위 | USER · P0 |
| 요구사항 | FR-071 |
| 사용 화면 | SCR-12 |

**응답**: `204` 본문 없음

**처리 규칙**

- 아직 보내지 않은 예정 알림에는 영향이 없다.

### 5.9 앨범(P1)

#### 5.9.1 앨범 만들기 (API-088)

기간과 주제를 정해 앨범 구성을 요청한다.

| 항목 | 내용 |
|---|---|
| 요청 | `POST /api/v1/pets/{pet_id}/albums` |
| 권한 · 우선순위 | OWNER · P1 |
| 요구사항 | FR-058, FR-059, FR-063 |
| 사용 화면 | SCR-05 |
| 중복 방지 | `Idempotency-Key` 헤더 필수 |

**경로 변수**: `pet_id` (반려동물 ID)

**Request Body**

| 필드명 | 타입 | 필수 | 제약 조건 | 설명 |
|---|---|---|---|---|
| `title` | string | N | 최대 50자. 없으면 기간으로 정함 | 제목 |
| `topic` | string | N | 최대 50자 | 주제 |
| `date_from` | string (date) | Y | - | 시작일 |
| `date_to` | string (date) | Y | date_from부터 오늘까지 | 종료일 |
| `photo_ids` | string (uuid) 배열 | N | 최대 30개, 기간 안의 내 사진 | 직접 고른 사진. 없으면 서버가 고름 |

```json
{
  "title": "초코의 첫 겨울",
  "topic": "눈 오는 날",
  "date_from": "2026-12-01",
  "date_to": "2026-12-31",
  "photo_ids": [
    "0193a1b2-0061-7000-8000-000000000061"
  ]
}
```

**응답**: `202` 앨범 (6.31)

```json
{
  "id": "0193a1b2-0081-7000-8000-000000000081",
  "status": "review",
  "title": "초코의 첫 겨울",
  "topic": null,
  "period_start": "2026-12-01",
  "period_end": "2026-12-31",
  "pages": [
    {
      "photo_ids": [
        "0193a1b2-0061-7000-8000-000000000061"
      ],
      "text": "첫눈이 온 날 공원을 뛰어다녔다.",
      "layout": "single"
    }
  ],
  "error_code": null
}
```

**이 API의 오류**

| 상태 코드 | 오류 코드 | 발생 조건 |
|---|---|---|
| 409 | `album_in_progress` | 이전 앨범이 preparing이거나 rendering임 |
| 400 | `no_photos` | 고른 조건에 앨범으로 만들 사진이 없음 |

**처리 규칙**

- 저장한 게시물과 활동만 쓴다. 기록에 없는 일, 방문, 의료 사실을 문구로 만들지 않는다.
- 사진은 최대 30장이다(잠정). 기간에 더 많으면 서버가 골라 제안하고 보호자가 바꿀 수 있다.
- AI를 쓸 수 없으면 문구 대신 기록 글을 그대로 넣어 제안한다.
- 끝내지 않은 이전 앨범(review, completed, failed)이 있으면 지우고 새로 만든다. 다시 열 수 없는 앨범이 새 요청을 막지 않게 하기 위함이다.

#### 5.9.2 앨범 조회 (API-096)

진행 상태와 제안한 쪽 구성을 조회한다.

| 항목 | 내용 |
|---|---|
| 요청 | `GET /api/v1/pets/{pet_id}/albums/{album_id}` |
| 권한 · 우선순위 | OWNER · P1 |
| 요구사항 | FR-060, FR-062, FR-063 |
| 사용 화면 | SCR-06 |

**경로 변수**: `pet_id` (반려동물 ID), `album_id` (앨범 ID)

**응답**: `200` 앨범 (6.31). 예시는 5.9.1 참조

**처리 규칙**

- preparing과 rendering이면 2초마다 조회한다.
- 앨범 목록, 완성 알림, 다시 열기는 없다(FR-060). 화면을 벗어나면 API-099로 취소한다.

#### 5.9.3 앨범 확정 (API-097)

보호자가 고친 구성대로 PDF를 만든다.

| 항목 | 내용 |
|---|---|
| 요청 | `POST /api/v1/pets/{pet_id}/albums/{album_id}/approval` |
| 권한 · 우선순위 | OWNER · P1 |
| 요구사항 | FR-060~062, NFR-003 |
| 사용 화면 | SCR-06 |
| 중복 방지 | `Idempotency-Key` 헤더 필수 |

**경로 변수**: `pet_id` (반려동물 ID), `album_id` (앨범 ID)

**Request Body**

| 필드명 | 타입 | 필수 | 제약 조건 | 설명 |
|---|---|---|---|---|
| `title` | string | Y | 1~50자 | 제목 |
| `pages` | object (앨범 쪽, 6.30) 배열 | Y | 1~30쪽 | 쪽 구성 전체 |

```json
{
  "title": "초코의 첫 겨울",
  "pages": [
    {
      "photo_ids": [
        "0193a1b2-0061-7000-8000-000000000061"
      ],
      "text": "첫눈이 온 날 공원을 뛰어다녔다.",
      "layout": "single"
    }
  ]
}
```

**응답**: `202` 앨범 (6.31). 예시는 5.9.1 참조

**이 API의 오류**

| 상태 코드 | 오류 코드 | 발생 조건 |
|---|---|---|
| 404 | `not_found` | 대상이 없거나 다른 회원의 기록임 (본문에 넣은 ID도 확인한다) |
| 409 | `invalid_status` | 현재 상태에서 할 수 없는 작업 |

**처리 규칙**

- review이거나, PDF 만들기에 실패한 failed일 때 쓸 수 있다. 구성 제안에 실패했으면 API-088로 새로 요청한다.
- 실패하면 만들던 파일을 지우고 쪽 구성은 남긴다. 다시 확정해도 앨범은 하나이다(FR-063).
- 다 만들면 completed가 되고 바로 내려받을 수 있다. 알림은 보내지 않는다.

#### 5.9.4 앨범 내려받기 (API-098)

완성된 PDF를 내려받는다.

| 항목 | 내용 |
|---|---|
| 요청 | `GET /api/v1/pets/{pet_id}/albums/{album_id}/file` |
| 권한 · 우선순위 | OWNER · P1 |
| 요구사항 | FR-060, FR-061, FR-063, NFR-004 |
| 사용 화면 | SCR-06 |

**경로 변수**: `pet_id` (반려동물 ID), `album_id` (앨범 ID)

**응답**: `200` `application/pdf` 파일

**이 API의 오류**

| 상태 코드 | 오류 코드 | 발생 조건 |
|---|---|---|
| 404 | `not_found` | 대상이 없거나, 이미 내려받아 지웠거나, 다른 회원의 기록임 |
| 409 | `invalid_status` | 현재 상태에서 할 수 없는 작업 |

**처리 규칙**

- 로그인한 주인만 받을 수 있다. 외부에 공개하는 주소는 없다.
- completed일 때만 받을 수 있다. 확정하기 전에는 `invalid_status`를 준다.
- 파일을 다 보내면 파일과 앨범 요청을 지운다. 다시 받으려면 새로 만든다.
- 내려받기가 끊기거나 내려받지 않은 파일을 지우는 때는 아직 정하지 않았다(8장).

#### 5.9.5 앨범 취소 (API-099)

내려받기 전의 앨범을 취소하고 지운다.

| 항목 | 내용 |
|---|---|
| 요청 | `DELETE /api/v1/pets/{pet_id}/albums/{album_id}` |
| 권한 · 우선순위 | OWNER · P1 |
| 요구사항 | FR-063 |
| 사용 화면 | SCR-05, SCR-06 |

**경로 변수**: `pet_id` (반려동물 ID), `album_id` (앨범 ID)

**응답**: `204` 본문 없음

**처리 규칙**

- 만들던 작업을 멈추고 파일과 구성을 지운다. 피드의 기록은 그대로이다.
- 화면을 벗어날 때도 호출한다. 만드는 중에 취소한 뒤 계속 고치려면 API-088로 새로 요청하고, 화면에 남은 구성으로 확정(API-097)한다.

### 5.10 공통 작업

#### 5.10.1 서비스 상태 확인 (API-081)

서버가 켜져 있는지 확인한다.

| 항목 | 내용 |
|---|---|
| 요청 | `GET /health` |
| 권한 · 우선순위 | PUBLIC · P0 |
| 요구사항 | NFR-032 |
| 사용 화면 | 운영 |

**응답**: `200` 서비스 상태 (6.42)

```json
{
  "status": "ok",
  "checks": {
    "database": "ok",
    "storage": "ok"
  }
}
```

**처리 규칙**

- `/api/v1` 없이 `/health`로 호출한다. 배포 환경의 자동 복구가 쓴다.
- `checks`는 빈 객체로 준다. 의존 서비스 확인은 `/health/ready`가 맡는다.

#### 5.10.2 서비스 준비 상태 확인 (API-082)

DB와 파일 저장소까지 정상인지 확인한다.

| 항목 | 내용 |
|---|---|
| 요청 | `GET /health/ready` |
| 권한 · 우선순위 | PUBLIC · P0 |
| 요구사항 | NFR-032 |
| 사용 화면 | 운영 |

**응답**: `200` 서비스 상태 (6.42). 예시는 5.10.1 참조

**처리 규칙**

- `/api/v1` 없이 `/health/ready`로 호출한다.
- 하나라도 이상이 있으면 같은 형식에 `status`를 unavailable로 담아 503으로 응답한다. 공통 오류 형식을 쓰지 않는 유일한 API이다.

---

## 6. 공통 데이터 구조

여러 API가 함께 쓰는 응답 객체이다. 모든 필드는 항상 응답에 있으며, null 열이 Y인 필드만 null일 수 있다.

### 6.1 기록 참조 (Ref)

| 필드명 | 타입 | null | 설명 |
|---|---|---|---|
| `type` | string | N | 기록 종류. 값: `activity`, `feed_post`, `photo`, `weight`, `health_note`, `medical_visit`, `medical_document`, `schedule`, `occurrence` |
| `id` | string (uuid) | N | 기록 ID |
| `date` | string (date) | Y | 화면 이동에 쓰는 날짜. 날짜가 없는 기록은 null |

- 화면 주소는 주지 않는다. 주소는 프론트엔드가 종류와 ID로 만든다(예: `/photos?post=<ID>`).

### 6.2 내 계정 (Me)

| 필드명 | 타입 | null | 설명 |
|---|---|---|---|
| `id` | string (uuid) | N | 회원 ID |
| `provider` | string | N | 가입한 소셜 계정. 값: `kakao`, `google` |
| `provider_email` | string | Y | 소셜 제공자가 알려준 이메일. 제공하지 않았으면 null |
| `pet_id` | string (uuid) | Y | 등록한 반려동물 ID. null이면 등록 화면으로 보낸다 |
| `created_at` | string (date-time) | N | 가입 일시 |

- 로그인 수단 연결, 비밀번호 관련 필드는 없다.

### 6.3 알림 설정 (NotificationSettings)

| 필드명 | 타입 | null | 설명 |
|---|---|---|---|
| `email` | string | Y | 알림용 이메일. 등록 전이면 null |
| `email_verified` | boolean | N | 수신 확인을 마쳤는지 |
| `email_enabled` | boolean | N | 이메일로도 알림을 받는지 |

### 6.4 반려동물 (Pet)

| 필드명 | 타입 | null | 설명 |
|---|---|---|---|
| `id` | string (uuid) | N | 반려동물 ID |
| `name` | string | N | 이름 |
| `species` | string | N | 종류. 값: `dog`, `cat` |
| `age_value` | integer | N | 보호자가 입력한 나이 |
| `age_unit` | string | N | 나이 단위. 값: `year`, `month` |
| `age_reference_date` | string (date) | N | 나이를 입력한 날짜 |
| `birth_date` | string (date) | Y | 생년월일 |
| `adopted_on` | string (date) | Y | 입양일. 나이 계산에는 쓰지 않는다 |
| `display_age` | string | N | 오늘 기준으로 서버가 계산한 나이 문구. 11개월까지 `N개월`, 12개월부터 `N살`이며 생년월일이 없으면 앞에 `약`을 붙인다 |
| `profile_photo_url` | string | Y | 대표 사진 주소. 없으면 null |

### 6.5 대화 (Conversation)

| 필드명 | 타입 | null | 설명 |
|---|---|---|---|
| `id` | string (uuid) | N | 대화 ID |
| `title` | string | N | 제목 |
| `state` | string | N | 대화 상태. 값: `idle`, `awaiting_clarification` |
| `last_message_at` | string (date-time) | Y | 마지막 메시지 일시 |
| `created_at` | string (date-time) | N | 생성 일시 |

### 6.6 피드 검색 조건 (SearchConditions)

| 필드명 | 타입 | null | 설명 |
|---|---|---|---|
| `date_from` | string (date) | Y | 시작일 |
| `date_to` | string (date) | Y | 종료일 |
| `activity_types` | string 배열 | N | 활동 유형. 값: `walk`, `vet`, `grooming`, `other` |
| `tags` | string 배열 | N | 태그 |
| `keywords` | string 배열 | N | 설명·제목에서 찾을 낱말 |

### 6.7 대화 상세 (ConversationDetail)

| 필드명 | 타입 | null | 설명 |
|---|---|---|---|
| `id` | string (uuid) | N | 대화 ID |
| `title` | string | N | 제목 |
| `state` | string | N | 대화 상태. 값: `idle`, `awaiting_clarification` |
| `last_message_at` | string (date-time) | Y | 마지막 메시지 일시 |
| `created_at` | string (date-time) | N | 생성 일시 |
| `search_conditions` | object (피드 검색 조건, 6.6) | Y | 이 대화의 마지막 피드 검색 조건. 검색한 적이 없으면 null |
| `search_post_ids` | string (uuid) 배열 | N | 마지막 검색 결과 게시물. 삭제된 게시물은 뺀다 |

### 6.8 결과 카드 (Card)

| 필드명 | 타입 | null | 설명 |
|---|---|---|---|
| `kind` | string | N | 카드 종류. 아래 표 참조. 값: `saved`, `question`, `follow_up`, `photo_review`, `draft`, `warning`, `answer`, `search_results`, `notice` |
| `title` | string | N | 카드 제목 |
| `body` | string | Y | 설명 |
| `target` | object (기록 참조, 6.1) | Y | 카드가 가리키는 기록 |
| `target_deleted` | boolean | N | 가리키던 기록이 나중에 삭제됐는지 |
| `details` | object (카드 항목, 6.9) 배열 | N | 카드에 보여줄 항목 |
| `post_ids` | string (uuid) 배열 | N | search_results일 때 찾은 게시물 |
| `photo_upload_id` | string (uuid) | Y | photo_review일 때 상태를 조회할 업로드 ID |
| `actions` | object (카드 버튼, 6.10) 배열 | N | 누를 수 있는 버튼 |

| kind | 쓰는 경우 | 저장 여부 |
|---|---|---|
| saved | 기록을 저장함 | 저장됨 |
| question | 모호한 값을 되물음 | 그 값만 저장 안 됨 |
| follow_up | 저장한 기록에 빠진 내용 하나를 이어서 물음. 답하지 않아도 됨 | 이미 저장됨 |
| photo_review | 사진을 검수하는 중이거나 그룹 확인을 기다림. 화면이 업로드 상태를 조회해 그룹 미리보기를 보여준다 | 확인 전 |
| draft | 진료 문서 초안이 준비됨 | 승인 전 |
| warning | 위험 음식을 먹었거나 먹은 것으로 의심됨 | 섭취 사실이 명확하면 별도 saved 카드로 저장 |
| answer | 음식·질병 질문에 답함 | 저장 안 됨 |
| search_results | 게시물을 찾음(P1) | 저장 안 됨 |
| notice | 지원 범위나 처리 결과를 안내함 | 저장 안 됨 |

### 6.9 카드 항목 (CardDetail)

| 필드명 | 타입 | null | 설명 |
|---|---|---|---|
| `label` | string | N | 항목 이름 |
| `value` | string | N | 값 |
| `badge` | string | Y | 강조 표시용 값(예: posting_default는 '게시일 기본값') |

### 6.10 카드 버튼 (CardAction)

| 필드명 | 타입 | null | 설명 |
|---|---|---|---|
| `id` | string | N | 버튼 ID |
| `label` | string | N | 버튼 문구 |

- 저장된 기록의 보기·수정·삭제 버튼은 목록에 넣지 않는다. 프론트엔드가 `target`을 보고 해당 API를 호출한다.

### 6.11 정보 출처 (Source)

| 필드명 | 타입 | null | 설명 |
|---|---|---|---|
| `title` | string | N | 자료 제목 |
| `source_org` | string | N | 출처 기관 |
| `source_url` | string | N | 원문 주소 |
| `source_updated_on` | string (date) | N | 자료 기준일 |

### 6.12 메시지 (Message)

| 필드명 | 타입 | null | 설명 |
|---|---|---|---|
| `id` | string (uuid) | N | 메시지 ID |
| `role` | string | N | 작성 주체. 값: `user`, `assistant` |
| `content` | string | N | 내용 |
| `input_source` | string | Y | 입력 방식. 챗봇 메시지는 null. 값: `text`, `voice` |
| `photo_upload_id` | string (uuid) | Y | 함께 보낸 사진 업로드. 없거나 정리됐으면 null |
| `photo_ids` | string (uuid) 배열 | N | 첨부한 사진. 삭제된 사진은 뺀다 |
| `cards` | object (결과 카드, 6.8) 배열 | N | 결과 카드 |
| `sources` | object (정보 출처, 6.11) 배열 | N | 답변 근거. 정보 답변과 섭취 경고에만 있다 |
| `created_at` | string (date-time) | N | 보낸 일시 |

### 6.13 챗봇 응답 (ChatReply)

| 필드명 | 타입 | null | 설명 |
|---|---|---|---|
| `user_message` | object (메시지, 6.12) | N | 저장된 보호자 메시지 |
| `assistant_message` | object (메시지, 6.12) | N | 챗봇 답변 |
| `conversation_state` | string | N | 처리 후 대화 상태. 값: `idle`, `awaiting_clarification` |

### 6.14 전사 결과 (Transcription)

| 필드명 | 타입 | null | 설명 |
|---|---|---|---|
| `transcript` | string | N | 전사문. 보호자가 고친 뒤 메시지로 보낸다 |

### 6.15 활동 (Activity)

| 필드명 | 타입 | null | 설명 |
|---|---|---|---|
| `id` | string (uuid) | N | 활동 ID |
| `activity_type` | string | N | 활동 유형. 값: `walk`, `vet`, `grooming`, `other` |
| `title` | string | N | 제목 |
| `description` | string | Y | 설명 |
| `occurred_on` | string (date) | N | 활동일 |
| `date_source` | string | N | 활동일 출처. 값: `user`, `posting_default`, `document` |
| `time_of_day` | string | Y | 시간대. null이면 '미입력'으로 표시. 값: `morning`, `afternoon`, `evening` |
| `occurred_time` | string (HH:MM) | Y | 보호자가 말한 정확한 시각 |
| `posted_at` | string (date-time) | N | 게시 일시 |
| `input_source` | string | N | 입력 방식. 값: `text`, `voice`, `document` |
| `feed_posts` | object (기록 참조, 6.1) 배열 | N | 연결된 피드 게시물 |

### 6.16 사진 (Photo)

| 필드명 | 타입 | null | 설명 |
|---|---|---|---|
| `id` | string (uuid) | N | 사진 ID |
| `post_id` | string (uuid) | Y | 사진이 속한 게시물 ID. 그룹을 확인하기 전이면 null |
| `position` | integer | Y | 게시물 안 순서(1~10). 좌우로 넘기는 순서이다. 저장 전이면 null |
| `image_url` | string | N | 원본 주소 |
| `thumbnail_url` | string | N | 썸네일 주소 |
| `width` | integer | N | 가로 픽셀 |
| `height` | integer | N | 세로 픽셀 |
| `comment` | string | Y | 한 줄 설명 |
| `taken_on` | string (date) | Y | 촬영일(참고값) |
| `taken_source` | string | Y | 촬영일 출처. 값: `user`, `exif` |
| `posted_at` | string (date-time) | N | 게시 일시 |
| `review_status` | string | N | 검수 상태. 값: `pending`, `passed`, `needs_check`, `failed` |
| `review_reason` | string | Y | needs_check, failed일 때의 사유 코드 |

### 6.17 피드 게시물 (FeedPost)

| 필드명 | 타입 | null | 설명 |
|---|---|---|---|
| `id` | string (uuid) | N | 게시물 ID |
| `content` | string | Y | 기록 글. 사진만 올렸으면 null |
| `photos` | object (사진, 6.16) 배열 | N | 사진 0~10장. 순서대로 준다 |
| `tags` | string 배열 | N | 태그 |
| `activity_date` | string (date) | N | 활동일. 피드 정렬 기준 |
| `activity_date_source` | string | N | 활동일 출처. 값: `user`, `posting_default` |
| `posted_at` | string (date-time) | N | 게시 일시 |
| `activity` | object (기록 참조, 6.1) | Y | 연결된 활동. 활동을 말하지 않았으면 null |

- 사진이 2장 이상이면 세로로 늘어놓지 않고 좌우로 넘겨 보여준다.
- 사진이 없는 게시물에는 `content`가 반드시 있다.

### 6.18 사진 그룹 (PhotoGroup)

| 필드명 | 타입 | null | 설명 |
|---|---|---|---|
| `photo_ids` | string (uuid) 배열 | N | 그룹에 넣은 사진. 보여줄 순서 |
| `label` | string | N | AI가 제안한 상황 이름. 추정값 |
| `content` | string | Y | 이 그룹에 넣을 글. 보낸 글에서 가져오며 없으면 null |
| `activity_type` | string | Y | 글에서 확인한 활동 유형. 글에 없으면 null. 값: `walk`, `vet`, `grooming`, `other` |
| `activity_key` | string | Y | 같은 활동으로 보이는 그룹끼리 같은 값 |
| `activity_date` | string (date) | N | 활동일 |
| `uncertain` | boolean | N | 구분이 확실하지 않은지 |

### 6.19 확인한 그룹 (PhotoGroupInput)

| 필드명 | 타입 | null | 설명 |
|---|---|---|---|
| `photo_ids` | string (uuid) 배열 | N | 그룹에 넣을 사진. 보여줄 순서 |
| `content` | string | Y | 기록 글. 최대 2,000자 |
| `activity_type` | string | Y | 활동 유형. 활동이 아니면 null. 값: `walk`, `vet`, `grooming`, `other` |
| `activity_key` | string | Y | 같은 활동인 그룹끼리 같은 값. 활동이 아니면 null |
| `activity_date` | string (date) | N | 활동일. 오늘까지 |
| `tags` | string 배열 | N | 태그. 최대 10개 |

- 요청 본문에만 쓴다.

### 6.20 사진 업로드 (PhotoUpload)

| 필드명 | 타입 | null | 설명 |
|---|---|---|---|
| `id` | string (uuid) | N | 업로드 ID |
| `status` | string | N | 처리 상태. 값: `reviewing`, `awaiting_confirmation`, `completed`, `cancelled` |
| `photos` | object (사진, 6.16) 배열 | N | 올린 사진 전체 |
| `reviewed_count` | integer | N | 검수를 마친 사진 수. 진행률 표시에 쓴다 |
| `groups` | object (사진 그룹, 6.18) 배열 | N | 제안한 그룹. awaiting_confirmation일 때만 있다 |
| `feed_posts` | object (기록 참조, 6.1) 배열 | N | 저장된 게시물. completed일 때만 있다 |
| `expires_at` | string (date-time) | N | 확인하지 않으면 지워지는 시각 |

### 6.21 건강 프로필 (HealthProfile)

| 필드명 | 타입 | null | 설명 |
|---|---|---|---|
| `is_neutered` | boolean | Y | 중성화 여부. null은 미기록 |
| `allergy_status` | string | Y | 알레르기. null은 미기록, none은 확인 후 없음. 값: `none`, `exists` |
| `allergy_note` | string | Y | 알레르기 내용 |
| `condition_status` | string | Y | 기존 질환. null은 미기록. 값: `none`, `exists` |
| `condition_note` | string | Y | 기존 질환 내용 |

### 6.22 몸무게 (Weight)

| 필드명 | 타입 | null | 설명 |
|---|---|---|---|
| `id` | string (uuid) | N | 측정 ID |
| `measured_on` | string (date) | N | 측정일 |
| `weight_kg` | number | N | 몸무게(kg) |
| `source` | string | N | 입력 출처. 값: `chat`, `document` |
| `medical_visit_id` | string (uuid) | Y | 출처 진료 기록 ID |

### 6.23 건강 메모 (HealthNote)

| 필드명 | 타입 | null | 설명 |
|---|---|---|---|
| `id` | string (uuid) | N | 메모 ID |
| `noted_on` | string (date) | N | 기록일 |
| `note_type` | string | N | 메모 유형. 값: `symptom`, `medication`, `other` |
| `content` | string | N | 내용 |
| `medical_visit_id` | string (uuid) | Y | 연결한 진료 기록 ID |

### 6.24 진료 세부 항목 (MedicalItem)

| 필드명 | 타입 | null | 설명 |
|---|---|---|---|
| `category` | string | N | 항목 구분(finding은 소견). 값: `test`, `prescription`, `vaccination`, `finding` |
| `name` | string | N | 항목 이름 |
| `value` | string | Y | 문서에 적힌 값 |
| `unit` | string | Y | 단위 |
| `note` | string | Y | 문서에 적힌 설명 |

### 6.25 진료 기록 (MedicalVisit)

| 필드명 | 타입 | null | 설명 |
|---|---|---|---|
| `id` | string (uuid) | N | 진료 기록 ID |
| `activity` | object (기록 참조, 6.1) | Y | 같은 방문의 병원 활동. 활동을 지웠으면 null |
| `visited_on` | string (date) | N | 진료일 |
| `hospital_name` | string | Y | 병원 이름. null은 미기록 |
| `visit_type` | string | N | 진료 구분. 값: `consultation`, `test`, `prescription`, `vaccination` |
| `summary` | string | N | 진료 요약 |
| `items` | object (진료 세부 항목, 6.24) 배열 | N | 세부 항목 |
| `document_type` | string | N | 원본 문서 종류. 값: `diagnosis`, `test_result`, `prescription`, `other` |
| `entry_method` | string | N | extracted(문서에서 읽음), manual(직접 입력). 값: `extracted`, `manual` |
| `approved_at` | string (date-time) | N | 승인 일시 |

### 6.26 진료 문서 초안 (MedicalDraft)

| 필드명 | 타입 | null | 설명 |
|---|---|---|---|
| `visited_on` | string (date) | Y | 진료일. 읽지 못했으면 null |
| `hospital_name` | string | Y | 병원 이름 |
| `visit_type` | string | Y | 진료 구분. 값: `consultation`, `test`, `prescription`, `vaccination` |
| `summary` | string | Y | 진료 요약 |
| `items` | object (진료 세부 항목, 6.24) 배열 | N | 세부 항목 |
| `document_type` | string | Y | 문서 종류. 값: `diagnosis`, `test_result`, `prescription`, `other` |
| `weight_kg` | number | Y | 문서에 적힌 몸무게 |
| `uncertain` | string 배열 | N | 읽지 못했거나 확실하지 않은 필드 이름 |

### 6.27 진료 문서 처리 (MedicalDocument)

| 필드명 | 타입 | null | 설명 |
|---|---|---|---|
| `id` | string (uuid) | N | 처리 ID |
| `status` | string | N | 처리 상태. 값: `uploaded`, `processing`, `needs_confirmation`, `review`, `completed`, `cancelled`, `failed`, `expired` |
| `masked_count` | integer | N | 가린 개인정보 수 |
| `unresolved_labels` | string 배열 | N | 가림이 부족해 전송을 보류한 항목 이름(예: 주소로 보이는 글자) |
| `draft` | object (진료 문서 초안, 6.26) | Y | review일 때의 초안 |
| `duplicate_visits` | object (기록 참조, 6.1) 배열 | N | 같은 문서로 보이는 기존 진료 기록(같은 날·같은 병원) |
| `same_visit_activities` | object (기록 참조, 6.1) 배열 | N | 같은 방문일 수 있는 병원 활동(같은 날). 있으면 보호자가 골라야 한다 |
| `medical_visit_id` | string (uuid) | Y | 승인해서 만들어진 진료 기록 ID |
| `error_code` | string | Y | failed일 때 사유(ocr_failed, unsupported_image 등) |
| `expires_at` | string (date-time) | N | 원본 자동 폐기 시각 |

### 6.28 활동 횟수 (ActivityCounts)

| 필드명 | 타입 | null | 설명 |
|---|---|---|---|
| `walk` | integer | N | 산책 횟수 |
| `vet` | integer | N | 병원 횟수 |
| `grooming` | integer | N | 미용 횟수 |

### 6.29 월별 개수 (FeedMonth)

| 필드명 | 타입 | null | 설명 |
|---|---|---|---|
| `month` | string | N | 달 |
| `post_count` | integer | N | 게시물 수 |
| `photo_count` | integer | N | 사진 수 |

### 6.30 앨범 쪽 (AlbumPage)

| 필드명 | 타입 | null | 설명 |
|---|---|---|---|
| `photo_ids` | string (uuid) 배열 | N | 이 쪽에 넣을 사진 1~4장 |
| `text` | string | Y | 문구. 저장된 기록에 있는 사실로만 쓴다 |
| `layout` | string | N | 배치. 값: `single`, `two`, `grid` |

### 6.31 앨범 (Album)

| 필드명 | 타입 | null | 설명 |
|---|---|---|---|
| `id` | string (uuid) | N | 앨범 ID |
| `status` | string | N | 처리 상태. 값: `preparing`, `review`, `rendering`, `completed`, `failed` |
| `title` | string | N | 제목 |
| `topic` | string | Y | 주제 |
| `period_start` | string (date) | N | 기간 시작일 |
| `period_end` | string (date) | N | 기간 종료일 |
| `pages` | object (앨범 쪽, 6.30) 배열 | N | 제안하거나 보호자가 고친 쪽 구성 |
| `error_code` | string | Y | 실패 사유 |

### 6.32 일정 회차 (Occurrence)

| 필드명 | 타입 | null | 설명 |
|---|---|---|---|
| `id` | string (uuid) | N | 회차 ID |
| `schedule_id` | string (uuid) | N | 일정 ID |
| `title` | string | N | 제목. 회차별 제목이 있으면 그 값 |
| `schedule_type` | string | N | 일정 카테고리. 값: `vet`, `medication`, `vaccination`, `grooming`, `hygiene`, `walk`, `exercise`, `care`, `training`, `outing`, `other` |
| `occurs_on` | string (date) | N | 날짜 |
| `start_time` | string (HH:MM) | Y | 시각(한국 시각). null이면 종일 |
| `is_recurring` | boolean | N | 반복 일정인지 |
| `recurrence_text` | string | Y | 반복 규칙 문구 |
| `status` | string | N | 회차 상태. 값: `planned`, `done`, `skipped` |
| `activity` | object (기록 참조, 6.1) | Y | 연결한 활동 |
| `remind_at` | string (date-time) | Y | 알림 예정 일시(당일 오전 6시 한국 시각). 산책이거나 당일 6시 이후 등록했으면 null |

### 6.33 일정 (Schedule)

| 필드명 | 타입 | null | 설명 |
|---|---|---|---|
| `id` | string (uuid) | N | 일정 ID |
| `title` | string | N | 제목 |
| `schedule_type` | string | N | 일정 카테고리. 값: `vet`, `medication`, `vaccination`, `grooming`, `hygiene`, `walk`, `exercise`, `care`, `training`, `outing`, `other` |
| `starts_on` | string (date) | N | 시작일 |
| `start_time` | string (HH:MM) | Y | 시각(한국 시각) |
| `rrule` | string | Y | 반복 규칙(RFC 5545) |
| `ends_on` | string (date) | Y | 반복 종료일. null이면 계속 반복 |
| `recurrence_text` | string | Y | 반복 규칙 문구 |
| `next_occurs_on` | string (date) | Y | 다음 예정 날짜. 끝난 일정이면 null |

### 6.34 캘린더 날짜 (CalendarDay)

| 필드명 | 타입 | null | 설명 |
|---|---|---|---|
| `date` | string (date) | N | 날짜 |
| `activities` | object (활동, 6.15) 배열 | N | 이 날의 활동 |
| `occurrences` | object (일정 회차, 6.32) 배열 | N | 이 날의 일정 회차 |

### 6.35 월 캘린더 (Calendar)

| 필드명 | 타입 | null | 설명 |
|---|---|---|---|
| `month` | string | N | 조회한 달 |
| `days` | object (캘린더 날짜, 6.34) 배열 | N | 활동이나 일정이 있는 날짜만 |

### 6.36 주별 산책 횟수 (TrendPoint)

| 필드명 | 타입 | null | 설명 |
|---|---|---|---|
| `week_start` | string (date) | N | 그 주의 월요일 |
| `count` | integer | Y | 산책 횟수. 그 주에 활동 기록이 전혀 없으면 null |

### 6.37 활동 통계 (Stats)

| 필드명 | 타입 | null | 설명 |
|---|---|---|---|
| `period` | string | N | 집계 단위. 값: `week`, `month` |
| `start_date` | string (date) | N | 집계 시작일 |
| `end_date` | string (date) | N | 집계 종료일 |
| `has_records` | boolean | N | 기간 안에 활동 기록이 있는지. false이면 '기록 없음'으로 표시 |
| `counts` | object (활동 횟수, 6.28) | Y | 활동별 횟수. 기록이 없으면 null |
| `days_without_records` | integer | N | 기록이 없는 날 수(오늘까지만 센다) |
| `walk_trend` | object (주별 산책 횟수, 6.36) 배열 | N | 최근 5주 산책 횟수 |

### 6.38 받은 알림 (Notification)

| 필드명 | 타입 | null | 설명 |
|---|---|---|---|
| `id` | string (uuid) | N | 알림 ID |
| `notification_type` | string | N | 알림 유형. schedule 외에는 P1. 값: `schedule`, `anniversary`, `inactive` |
| `pet_id` | string (uuid) | Y | 관련 반려동물. 계정 알림이면 null |
| `title` | string | N | 제목 |
| `body` | string | N | 내용 |
| `target` | object (기록 참조, 6.1) | Y | 관련 일정 회차. 지웠거나 없는 유형이면 null |
| `target_date` | string (date) | Y | 이동할 캘린더 날짜. 일정 알림에만 있다 |
| `is_read` | boolean | N | 확인했는지 |
| `email_status` | string | N | 이메일 발송 상태. none은 주소가 없거나 꺼져 있어 앱 알림만 보낸 경우이며 실패가 아니다. 값: `none`, `pending`, `sent`, `failed`, `cancelled` |
| `created_at` | string (date-time) | N | 발생 일시 |

### 6.39 읽지 않은 알림 수 (UnreadCount)

| 필드명 | 타입 | null | 설명 |
|---|---|---|---|
| `count` | integer | N | 읽지 않은 알림 수 |

### 6.40 홈 요약 (Home)

| 필드명 | 타입 | null | 설명 |
|---|---|---|---|
| `recent_posts` | object (피드 게시물, 6.17) 배열 | N | 최근 피드 게시물 최대 4개 |
| `recent_activities` | object (활동, 6.15) 배열 | N | 최근 활동 최대 4건 |
| `recent_health_notes` | object (건강 메모, 6.23) 배열 | N | 최근 건강 메모 최대 3건 |
| `recent_medical_visits` | object (진료 기록, 6.25) 배열 | N | 최근 진료 기록 최대 2건 |
| `upcoming_occurrences` | object (일정 회차, 6.32) 배열 | N | 다가오는 일정 최대 3건 |

### 6.41 피드 검색 결과 (PhotoSearch)

| 필드명 | 타입 | null | 설명 |
|---|---|---|---|
| `conditions` | object (피드 검색 조건, 6.6) | N | 해석한 조건 |
| `items` | object (피드 게시물, 6.17) 배열 | N | 찾은 게시물 |
| `next_cursor` | string | Y | 다음 페이지 값 |

### 6.42 서비스 상태 (HealthStatus)

| 필드명 | 타입 | null | 설명 |
|---|---|---|---|
| `status` | string | N | 상태. 값: `ok`, `unavailable` |
| `checks` | object | N | 의존 서비스별 상태 |

---

## 7. 요구사항 추적표

P0·P1 기능 요구사항 71개와 API의 연결이다.

| 요구사항 ID | 요구사항명 | 우선순위 | API ID |
|---|---|---|---|
| FR-001 | 구글·카카오 간편로그인 회원가입 | P0 | API-005, API-006 |
| FR-002 | 소셜 로그인·로그아웃·세션 관리 | P0 | API-003, API-004, API-005, API-006 |
| FR-003 | 프로필을 통한 계정 정보 관리 | P0 | API-007 |
| FR-004 | 계정당 반려동물 한 번 등록 | P0 | API-016, API-017 |
| FR-005 | 카카오 간편로그인 | P0 | API-005, API-006 |
| FR-006 | 구글 간편로그인 | P0 | API-005, API-006 |
| FR-007 | 알림용 이메일 등록·수신 확인 | P0 | API-011, API-012, API-013, API-014 |
| FR-008 | 내 계정의 관리 메뉴 구성 | P0 | API-007 |
| FR-009 | 즉시 회원 탈퇴·복구 없음 | P1 | API-005, API-015 |
| FR-010 | 단일 반려동물 프로필 등록·수정 | P0 | API-016, API-017, API-018 |
| FR-017 | 홈 최근 기록·일정 연결 | P0 | API-019 |
| FR-018 | 챗봇 시작 안내·허용 질문 | P0 | API-020 |
| FR-019 | 챗봇 의도 분류 | P0 | API-025 |
| FR-020 | 일반 기록 자동 저장·불확실성 확인 | P0 | API-025, API-026, API-093 |
| FR-021 | 문서 유형·실패 대응 | P0 | API-052, API-053, API-056 |
| FR-022 | 음성 인식 입력 | P0 | API-027 |
| FR-023 | 채팅 첨부파일 보존 구분 | P0 | API-052, API-056 |
| FR-024 | 후속 질문형 대화와 확인 | P0 | API-025, API-026, API-093, API-094 |
| FR-025 | 과거 대화 목록·재열람 | P1 | API-021, API-022, API-024 |
| FR-026 | 대화 생성·개별 삭제 | P1 | API-020, API-023 |
| FR-027 | 연속 대화 사진 검색 | P1 | API-022, API-025 |
| FR-028 | 통합 피드 사진 업로드 | P0 | API-025, API-032 |
| FR-029 | 피드 기록·코멘트·태그 편집 | P0 | API-086, API-036 |
| FR-030 | 이미지·텍스트 AI 분류와 확인 | P0 | API-032, API-092, API-093 |
| FR-031 | 통합 피드 목록·상세 | P0 | API-083, API-085, API-033, API-034, API-035 |
| FR-032 | 촬영일·활동일·게시일 분리 | P0 | API-032, API-086, API-034, API-036 |
| FR-033 | 사진 변경과 활동 기록 연동 | P0 | API-086 |
| FR-034 | 피드 사진·게시물 삭제 | P0 | API-094, API-087, API-037 |
| FR-035 | 사진 10장 제한·2장 단위 검수 작업 | P0 | API-032, API-092 |
| FR-036 | 다중 상황 구분·그룹 수정 | P0 | API-092, API-093 |
| FR-037 | 피드 멀티 사진 좌우 넘김 | P0 | API-083, API-035 |
| FR-038 | 기록량 증가 시 탐색 | P0 | API-083, API-084 |
| FR-039 | 사진 촬영일 메타데이터 추출 | P1 | API-032 |
| FR-040 | 기존 활동에 사진 사후 연결 | P1 | API-028, API-038, API-039 |
| FR-041 | 통합 피드 자연어 복합 검색 | P1 | API-040 |
| FR-042 | 챗봇 활동 등록·수정 | P0 | API-025, API-028, API-030, API-031 |
| FR-043 | 동일 활동의 중복 생성 방지 | P0 | API-025, API-093 |
| FR-044 | 활동 시간대 | P0 | API-025, API-030 |
| FR-045 | 자동 저장 결과·수정 접근 | P0 | API-024, API-025, API-029, API-085 |
| FR-046 | 게시물과 활동의 다대일 연결·집계 | P0 | API-029, API-093 |
| FR-047 | 수기 건강 사실·몸무게 입력 | P0 | API-025, API-026 |
| FR-048 | 챗봇 진단서 추출·원본 폐기 | P0 | API-052, API-053, API-054, API-095 |
| FR-049 | 건강 프로필 | P0 | API-041, API-042 |
| FR-050 | 몸무게 측정 이력 | P0 | API-043, API-044, API-045 |
| FR-051 | 몸무게 변화 그래프 | P0 | API-043 |
| FR-052 | 진료 이력 구조화 | P0 | API-049, API-050, API-051, API-055, API-095 |
| FR-053 | 건강 메모 조회·수정·삭제 | P0 | API-046, API-047, API-048 |
| FR-054 | 추출값 검토와 중복 확인 | P0 | API-053, API-055, API-095 |
| FR-055 | 문서 정보 최소 저장 | P0 | API-052, API-055 |
| FR-056 | 건강관리 기록 PDF 내보내기 | P0 | API-057 |
| FR-057 | 건강기록과 실제 병원 방문 연계 | P0 | API-049, API-051, API-055, API-095, API-075 |
| FR-058 | 일회성 앨범 만들기 요청 | P1 | API-088 |
| FR-059 | 확정 기록 기반 앨범 구성 | P1 | API-088 |
| FR-060 | 앨범 미리보기·일회성 결과 생성 | P1 | API-096, API-097, API-098 |
| FR-061 | 앨범 결과물 PDF 내보내기 | P1 | API-097, API-098 |
| FR-062 | 앨범 사진 배열·페이지 레이아웃 | P1 | API-096, API-097 |
| FR-063 | 앨범 결과물 처리 상태·재시도 | P1 | API-088, API-096, API-098, API-099 |
| FR-064 | 과거 활동 표시 | P0 | API-028, API-029, API-070 |
| FR-065 | 미래 일정 등록 | P0 | API-025, API-070, API-089, API-071, API-072, API-073, API-074 |
| FR-066 | 반복 일정 | P0 | API-025, API-089, API-071, API-072, API-073 |
| FR-067 | 일정 완료 처리 | P0 | API-028, API-071 |
| FR-068 | 공통 활동 기록의 날짜 동기화 | P0 | API-030, API-070 |
| FR-069 | 산책·병원·미용 주간·월간 통계 | P0 | API-075 |
| FR-070 | 인앱·이메일 일정 알림 | P0 | API-011, API-013, API-076 |
| FR-071 | 받은 알림 목록 | P0 | API-076, API-077, API-078, API-079, API-090, API-091 |
| FR-072 | 확장 알림 유형(P1·P2) | P1 | API-076 |
| FR-073 | 위험 음식 질문·섭취 여부 판별 | P0 | API-025 |
| FR-074 | 위험 음식 자동 경고 및 근거 제공 | P0 | API-025 |
| FR-075 | 일반 질병 정보 RAG 질의응답 | P0 | API-025 |
| FR-077 | 상단 알림 아이콘 위치 | P0 | API-077 |
| FR-078 | 아이콘 사이드바·호버 펼침 | P0 | 화면 동작이라 API 없음 |

---

## 8. 확정할 사항

**기획서 담당자와 먼저 정할 것**

| 항목 | 이 문서에 적용한 값 | 확인할 내용 |
|---|---|---|
| 상황을 하나로 볼 기준 | 설정값. 확실할 때만 바로 저장 | 프로토타입으로 신뢰도 기준과 정확도 목표(잠정 85%) 확정 |
| 확인하지 않은 사진 | 7일 뒤 삭제 | 기획서에 기준이 없음 |
| 앨범 | 최대 30장 | 도입 여부, 사진 수, 비용 한도 |
| 내려받지 않은 앨범 | 새 앨범을 만들 때 지움 | 새로 만들지 않거나 내려받기가 끊겼을 때 임시 파일을 지우는 때. 기획서에 기준이 없음 |
| 직접 입력한 진료 기록 | 승인한 문서와 같게 병원 방문 1회로 집계 | 집계에 넣을지 |
| 일정 카테고리 | 11개 값 그대로 응답(기획서 7.2) | 간결하게 묶을지. 화면에서만 묶으면 API는 그대로이다 |

**그 밖에 정할 것**

| 항목 | 이 문서에 적용한 값 | 확인할 내용 |
|---|---|---|
| 인증 구현 | FastAPI 직접 구현, 쿠키 전달, 액세스 15분·리프레시 14일 | DB 스키마 설계서 12.3절과 함께 확정 |
| 다른 회원 기록 접근 | 404 | 기록이 있다는 사실을 숨기기 위함. `backend/AGENTS.md`의 403은 CSRF 실패에만 쓴다 |
| 실시간 전사 표시 | 녹음을 마친 뒤 전사하는 API만 정의 | STT 제공자와 실시간 전송 방식 |
| 요청 제한, 파일 크기 | 2.11절의 값 | 구현하면서 조정 |
| 반려동물 대표 사진 | `profile_photo_url`은 현재 항상 null | 홈에는 대표 사진이 있지만 지정하는 화면이 없다 |
| 아이폰 HEIC 사진 | 지원하지 않음 | 데스크톱 웹에서 올리는 경우가 많으면 다시 검토 |
