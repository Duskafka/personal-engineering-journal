---
layout: default
---

{% raw %}
<!-- 자동 생성 파일: scripts/card.py가 만듭니다. 직접 수정하면 다음 실행 때 덮어씌워집니다. -->

<a href="https://github.com/Duskafka/personal-engineering-journal"><img src="https://raw.githubusercontent.com/Duskafka/personal-engineering-journal/main/stats/card-light.svg" alt="Engineering Journal"></a>

매일 하나씩 받은 백엔드 기술 질문과, 고민을 마친 주제의 기록입니다.

[저장소](https://github.com/Duskafka/personal-engineering-journal) · [체크리스트](https://github.com/Duskafka/personal-engineering-journal/blob/main/CHECKLIST.md) · [배지 갤러리](https://github.com/Duskafka/personal-engineering-journal/blob/main/BADGES.md)

# 주제 색인

완료 5 · 남음 23 · 주 연속 0주

## java (1)

| 날짜 | 주제 | 난이도 | 상태 |
|---|---|---|---|
| 2026-12-26 | [동시 요청이 몰리는 Spring Boot 상품 배치 변환에서 순차 반복문, 순차 스트림, 병렬 스트림 중 어떤 처리 방식으로 CPU 비용과 지연 시간을 균형 있게 설계할까?](https://github.com/Duskafka/personal-engineering-journal/blob/main/topics/2026/12/2026-12-26-java-list-transformation-concurrency.md) | 중급 | 남음 |

## spring (2)

| 날짜 | 주제 | 난이도 | 상태 |
|---|---|---|---|
| 2026-12-27 | [Spring Boot로 5,000건의 주문 상태를 일괄 변경할 때 롤백 범위와 락 보유 시간을 줄이려면 단일 트랜잭션, 청크별 트랜잭션, 건별 독립 트랜잭션 중 어느 경계를 선택할까?](https://github.com/Duskafka/personal-engineering-journal/blob/main/topics/2026/12/2026-12-27-spring-batch-transaction-boundaries.md) | 중급 | 남음 |
| 2026-12-10 | [주문 저장과 Kafka 이벤트 발행의 불일치를 줄이려면 Spring에서 어떤 처리 방식을 선택해야 할까?](https://github.com/Duskafka/personal-engineering-journal/blob/main/topics/2026/12/2026-12-10-spring-kafka-transaction-boundary.md) | 중급 | 완료 12-13 |

## jpa (1)

| 날짜 | 주제 | 난이도 | 상태 |
|---|---|---|---|
| 2026-12-28 | [주문 목록 한 페이지의 조회 방식으로 페치 조인, 엔티티 그래프, DTO 직접 조회 중 무엇을 선택해 연관 데이터의 지연과 일관성을 맞추어야 하는가?](https://github.com/Duskafka/personal-engineering-journal/blob/main/topics/2026/12/2026-12-28-jpa-list-loading-strategy.md) | 중급 | 남음 |

## database (3)

| 날짜 | 주제 | 난이도 | 상태 |
|---|---|---|---|
| 2026-12-29 | [한정 수량 신청을 처리할 때 초과 판매를 막으면서 경합과 재시도 비용을 감당하려면 어떤 데이터베이스 동시성 제어 방식을 선택해야 할까?](https://github.com/Duskafka/personal-engineering-journal/blob/main/topics/2026/12/2026-12-29-seat-inventory-concurrency.md) | 중급 | 남음 |
| 2026-12-12 | [상품 목록 조회에서 복합 인덱스의 컬럼 순서와 단일 컬럼 인덱스 조합 중 무엇을 선택할까?](https://github.com/Duskafka/personal-engineering-journal/blob/main/topics/2026/12/2026-12-12-product-list-index-order.md) | 중급 | 남음 |
| 2026-12-07 | [데이터베이스의 정합성을 유지하면서 읽기 성능을 높이기 위해 비정규화를 도입할 때, 어느 지점까지 감수하고 어떤 대체 수단을 선택해야 하는가?](https://github.com/Duskafka/personal-engineering-journal/blob/main/topics/2026/12/2026-12-07-database-denormalization-consistency-tradeoff.md) | 중급 | 완료 12-08 |

## cache (2)

| 날짜 | 주제 | 난이도 | 상태 |
|---|---|---|---|
| 2026-12-30 | [주문 상태가 데이터베이스에 갱신된 뒤 API가 오래된 값을 반환하지 않도록 캐시 갱신 방식은 무엇으로 정해야 할까?](https://github.com/Duskafka/personal-engineering-journal/blob/main/topics/2026/12/2026-12-30-cache-consistency-for-order-status.md) | 중급 | 남음 |
| 2026-12-13 | [인기 상품 상세 캐시가 만료될 때 원본 조회 폭주를 막기 위해 어떤 갱신 방식을 선택할까?](https://github.com/Duskafka/personal-engineering-journal/blob/main/topics/2026/12/2026-12-13-cache-stampede-refresh-strategy.md) | 중급 | 남음 |

## messaging (2)

| 날짜 | 주제 | 난이도 | 상태 |
|---|---|---|---|
| 2026-12-31 | [Kafka 소비자가 임시 장애를 재시도할 때 정상 이벤트 지연을 줄이는 재처리 방식은 무엇으로 선택해야 하는가?](https://github.com/Duskafka/personal-engineering-journal/blob/main/topics/2026/12/2026-12-31-kafka-consumer-retry-strategy.md) | 중급 | 남음 |
| 2026-12-14 | [Kafka에서 같은 주문 이벤트가 재처리될 때 멱등성 기록을 어디에 두고 중복 부수효과를 막아야 하는가?](https://github.com/Duskafka/personal-engineering-journal/blob/main/topics/2026/12/2026-12-14-kafka-consumer-idempotency-record-location.md) | 중급 | 남음 |

## concurrency (2)

| 날짜 | 주제 | 난이도 | 상태 |
|---|---|---|---|
| 2027-01-01 | [스케줄러가 중복 실행될 때 단일 리더, 분산 잠금, 동시 실행 허용 중 어떤 방식으로 실행을 직렬화해야 하는가?](https://github.com/Duskafka/personal-engineering-journal/blob/main/topics/2027/01/2027-01-01-scheduler-duplicate-execution-concurrency.md) | 중급 | 남음 |
| 2026-12-15 | [Spring Boot 주문 처리 서비스의 계정별 잔액을 공유 맵에서 갱신할 때 전역 잠금, 키별 잠금, 원자적 재시도 중 어느 방식으로 직렬화할까?](https://github.com/Duskafka/personal-engineering-journal/blob/main/topics/2026/12/2026-12-15-choose-concurrency-control-for-account-balance.md) | 중급 | 남음 |

## jvm (2)

| 날짜 | 주제 | 난이도 | 상태 |
|---|---|---|---|
| 2027-01-02 | [Spring Boot 배치 변환에서 힙 할당이 급증할 때 GC 변경 대신 어떤 임시 객체 처리 방식으로 전환해야 하는가?](https://github.com/Duskafka/personal-engineering-journal/blob/main/topics/2027/01/2027-01-02-jvm-batch-object-allocation.md) | 중급 | 남음 |
| 2026-12-16 | [Spring Boot 결제 서비스의 응답 지연을 줄이기 위해 G1 GC 튜닝, ZGC 전환, 힙 크기 상향 중 어느 선택을 우선해야 할까?](https://github.com/Duskafka/personal-engineering-journal/blob/main/topics/2026/12/2026-12-16-jvm-gc-strategy-for-latency.md) | 중급 | 남음 |

## operating-system (2)

| 날짜 | 주제 | 난이도 | 상태 |
|---|---|---|---|
| 2026-12-17 | [Spring 서비스에서 소켓과 파일이 늘어 Linux 파일 디스크립터가 부족해질 때, 프로세스 상한을 높일지 연결 수를 제한할지 재사용을 늘릴지 어떻게 결정할까?](https://github.com/Duskafka/personal-engineering-journal/blob/main/topics/2026/12/2026-12-17-linux-file-descriptor-capacity.md) | 중급 | 남음 |
| 2026-12-11 | [외부 응답을 기다리는 연결이 많아지는 Spring Boot 서비스에서 블로킹 스레드 방식과 논블로킹 이벤트 루프 방식 중 무엇을 선택할까?](https://github.com/Duskafka/personal-engineering-journal/blob/main/topics/2026/12/2026-12-11-blocking-vs-nonblocking-io.md) | 중급 | 완료 12-12 |

## network (1)

| 날짜 | 주제 | 난이도 | 상태 |
|---|---|---|---|
| 2026-12-18 | [Spring Boot 서비스가 외부 HTTP 장애를 견뎌야 할 때 재시도 예산과 서킷 브레이커 중 어느 경계를 선택해야 할까?](https://github.com/Duskafka/personal-engineering-journal/blob/main/topics/2026/12/2026-12-18-http-retry-circuit-boundary.md) | 중급 | 남음 |

## api-design (1)

| 날짜 | 주제 | 난이도 | 상태 |
|---|---|---|---|
| 2026-12-19 | [상품 목록 API의 뒤늦은 추가와 대량 삭제가 모두 발생할 때, 각 페이지가 누락과 중복을 얼마나 줄이는 방식으로 페이지네이션을 선택해야 하는가?](https://github.com/Duskafka/personal-engineering-journal/blob/main/topics/2026/12/2026-12-19-stable-product-list-pagination.md) | 중급 | 남음 |

## security (1)

| 날짜 | 주제 | 난이도 | 상태 |
|---|---|---|---|
| 2026-12-20 | [Spring Boot의 사용자 인증에서 권한 변경과 탈퇴를 즉시 반영하려면 서버 세션, 무상태 JWT, Redis 기반 JWT 무효화 중 어떤 방식으로 토큰 검증을 설계해야 하는가?](https://github.com/Duskafka/personal-engineering-journal/blob/main/topics/2026/12/2026-12-20-spring-security-token-revocation.md) | 중급 | 남음 |

## testing (3)

| 날짜 | 주제 | 난이도 | 상태 |
|---|---|---|---|
| 2026-12-21 | [외부 결제 API의 타임아웃과 재시도 복구를 검증할 때, 단위 수준의 가짜 구현과 실제 HTTP 경계의 대역 중 무엇을 테스트 경계로 선택할까?](https://github.com/Duskafka/personal-engineering-journal/blob/main/topics/2026/12/2026-12-21-payment-api-timeout-retry-test-boundary.md) | 중급 | 남음 |
| 2026-12-09 | [공유 데이터로 묶인 테스트가 새벽 1시에만 실패할 때, 테스트 격리와 실행 속도 중 무엇을 우선해 재설계할 것인가?](https://github.com/Duskafka/personal-engineering-journal/blob/main/topics/2026/12/2026-12-09-test-isolation-under-time-pressure.md) | 초급 | 완료 12-11 |
| 2026-12-09 | [배포 속도를 유지하면서 장애를 조기에 발견하는 테스트 계층은 어디까지 자동화하고 수동 검증에 맡겨야 하는가?](https://github.com/Duskafka/personal-engineering-journal/blob/main/topics/2026/12/2026-12-09-balancing-test-automation-and-release-confidence.md) | 중급 | 남음 |

## observability (1)

| 날짜 | 주제 | 난이도 | 상태 |
|---|---|---|---|
| 2026-12-22 | [Spring Boot 주문 서비스의 지연 시간과 오류가 동시에 변할 때, 장애를 감지할 신호 조합과 임계값을 무엇을 기준으로 정할까?](https://github.com/Duskafka/personal-engineering-journal/blob/main/topics/2026/12/2026-12-22-spring-observability-alert-signals.md) | 중급 | 남음 |

## infra (1)

| 날짜 | 주제 | 난이도 | 상태 |
|---|---|---|---|
| 2026-12-23 | [컨테이너로 배포된 Spring Boot 서비스의 비밀값을 즉시 변경하되 재시작 시간을 줄이려면 프로세스 재시작과 동적 갱신 중 어떤 운영 방식을 선택해야 하는가?](https://github.com/Duskafka/personal-engineering-journal/blob/main/topics/2026/12/2026-12-23-spring-secret-refresh-deployment.md) | 중급 | 남음 |

## architecture (1)

| 날짜 | 주제 | 난이도 | 상태 |
|---|---|---|---|
| 2026-12-24 | [주문 결제 과정의 재고 예약·할인 적용·주문 검증 규칙을 도메인 모델과 애플리케이션 계층 중 어디에 배치해야 하는가?](https://github.com/Duskafka/personal-engineering-journal/blob/main/topics/2026/12/2026-12-24-order-domain-rule-placement.md) | 중급 | 남음 |

## system-design (2)

| 날짜 | 주제 | 난이도 | 상태 |
|---|---|---|---|
| 2026-12-25 | [보고서 생성에 수십 초가 걸리고 동시 요청도 몰릴 수 있을 때, 요청 처리와 완료 알림을 어떤 방식으로 설계할까?](https://github.com/Duskafka/personal-engineering-journal/blob/main/topics/2026/12/2026-12-25-long-running-report-workflow.md) | 중급 | 남음 |
| 2026-12-08 | [트래픽 급증으로 모든 요청을 제시간에 처리할 수 없을 때, 핵심 기능의 지연 시간을 지키면서 어떤 요청을 제한하거나 지연해야 할까?](https://github.com/Duskafka/personal-engineering-journal/blob/main/topics/2026/12/2026-12-08-overload-management-priorities.md) | 중급 | 완료 12-08 |

{% endraw %}
