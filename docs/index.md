---
layout: default
---

{% raw %}
<!-- 자동 생성 파일: scripts/card.py가 만듭니다. 직접 수정하면 다음 실행 때 덮어씌워집니다. -->

<a href="https://github.com/Duskafka/personal-engineering-journal"><img src="https://raw.githubusercontent.com/Duskafka/personal-engineering-journal/main/stats/card-light.svg" alt="Engineering Journal"></a>

매일 하나의 기술 질문을 고민하고, AI의 반론과 후속 질문으로 생각을 다듬은 기록입니다. 충분히 깊어지면 내 논증을 결론으로 정리합니다.

[저장소](https://github.com/Duskafka/personal-engineering-journal) · [진행 중인 고민](https://github.com/Duskafka/personal-engineering-journal/issues?q=is%3Aissue+label%3Atopic+is%3Aopen) · [배지 갤러리](https://github.com/Duskafka/personal-engineering-journal/blob/main/BADGES.md)

# 주제 색인

완료 5 · 진행 중 1 · 주 연속 1주 · 내 댓글 25 · 평균 토론 턴 5.0

## spring (1)

| 날짜 | 주제 | 난이도 | 상태 | 내 댓글 | 결론 |
|---|---|---|---|---|---|
| 2026-12-10 | [주문 저장과 Kafka 이벤트 발행의 불일치를 줄이려면 Spring에서 어떤 처리 방식을 선택해야 할까?](https://github.com/Duskafka/personal-engineering-journal/blob/main/topics/2026/12/2026-12-10-spring-kafka-transaction-boundary.md) | 중급 | 완료 12-13 | 5 | 복구 방법은 다음과 같은 방법이 있다고 생각해 |

## database (2)

| 날짜 | 주제 | 난이도 | 상태 | 내 댓글 | 결론 |
|---|---|---|---|---|---|
| 2026-12-12 | [상품 목록 조회에서 복합 인덱스의 컬럼 순서와 단일 컬럼 인덱스 조합 중 무엇을 선택할까?](https://github.com/Duskafka/personal-engineering-journal/blob/main/topics/2026/12/2026-12-12-product-list-index-order.md) | 중급 | 진행 중 | - | - |
| 2026-12-07 | [데이터베이스의 정합성을 유지하면서 읽기 성능을 높이기 위해 비정규화를 도입할 때, 어느 지점까지 감수하고 어떤 대체 수단을 선택해야 하는가?](https://github.com/Duskafka/personal-engineering-journal/blob/main/topics/2026/12/2026-12-07-database-denormalization-consistency-tradeoff.md) | 중급 | 완료 12-08 | 4 | 읽기 빈도와 데이터의 성격을 기준으로 비정규화를 제한적으로 도입해야 한다고 본다. 현재 제약을 결정하는 데… |

## operating-system (1)

| 날짜 | 주제 | 난이도 | 상태 | 내 댓글 | 결론 |
|---|---|---|---|---|---|
| 2026-12-11 | [외부 응답을 기다리는 연결이 많아지는 Spring Boot 서비스에서 블로킹 스레드 방식과 논블로킹 이벤트 루프 방식 중 무엇을 선택할까?](https://github.com/Duskafka/personal-engineering-journal/blob/main/topics/2026/12/2026-12-11-blocking-vs-nonblocking-io.md) | 중급 | 완료 12-12 | 8 | 서버가 감당할 대기 요청 수를 먼저 제한하는 게 좋을 것 같아. 사용자에게는 기다려달라고 UI를 띄우주면… |

## testing (2)

| 날짜 | 주제 | 난이도 | 상태 | 내 댓글 | 결론 |
|---|---|---|---|---|---|
| 2026-12-09 | [공유 데이터로 묶인 테스트가 새벽 1시에만 실패할 때, 테스트 격리와 실행 속도 중 무엇을 우선해 재설계할 것인가?](https://github.com/Duskafka/personal-engineering-journal/blob/main/topics/2026/12/2026-12-09-test-isolation-under-time-pressure.md) | 초급 | 완료 12-11 | 4 | 공유 데이터와 쓰기 테스트 데이터는 가능한 한 격리하고, 특히 쓰기 테스트는 각 테스트의 샌드박스에서 수행… |
| 2026-12-09 | [배포 속도를 유지하면서 장애를 조기에 발견하는 테스트 계층은 어디까지 자동화하고 수동 검증에 맡겨야 하는가?](https://github.com/Duskafka/personal-engineering-journal/blob/main/topics/2026/12/2026-12-09-balancing-test-automation-and-release-confidence.md) | 중급 | 건너뜀 12-11 | - | - |

## system-design (1)

| 날짜 | 주제 | 난이도 | 상태 | 내 댓글 | 결론 |
|---|---|---|---|---|---|
| 2026-12-08 | [트래픽 급증으로 모든 요청을 제시간에 처리할 수 없을 때, 핵심 기능의 지연 시간을 지키면서 어떤 요청을 제한하거나 지연해야 할까?](https://github.com/Duskafka/personal-engineering-journal/blob/main/topics/2026/12/2026-12-08-overload-management-priorities.md) | 중급 | 완료 12-08 | 4 | 과부하 대응은 요청의 중요도와 성격에 따라 나눠야 한다. 예약 가능 여부는 예약 직전과 처리 로직 안에서… |

{% endraw %}
