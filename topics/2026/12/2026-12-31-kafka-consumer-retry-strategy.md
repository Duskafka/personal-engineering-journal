---
date: 2026-12-31
title: "Kafka 소비자가 임시 장애를 재시도할 때 정상 이벤트 지연을 줄이는 재처리 방식은 무엇으로 선택해야 하는가?"
category: messaging
labels: [messaging, concurrency, observability]
difficulty: 중급
model: "copilot/auto"
---

# Kafka 소비자가 임시 장애를 재시도할 때 정상 이벤트 지연을 줄이는 재처리 방식은 무엇으로 선택해야 하는가?

![분야: messaging · concurrency · observability](https://img.shields.io/badge/%EB%B6%84%EC%95%BC-messaging%20%C2%B7%20concurrency%20%C2%B7%20observability-1D76DB?style=flat-square)

![난이도: 중급](https://img.shields.io/badge/%EB%82%9C%EC%9D%B4%EB%8F%84-%EC%A4%91%EA%B8%89-yellow?style=flat-square)

## 고민 배경

결제 이벤트 처리 실패가 발생할 때 재시도 방식에 따라 정상 이벤트의 소비 지연과 복구 시간이 크게 달라진다. 실패 건을 무작정 같은 컨슈머에서 반복하면 파티션 순서를 지키는 대신 전체 처리량이 밀릴 수 있다.

## 실무 맥락

Spring Boot Kafka 컨슈머가 외부 결제 조회가 일시적으로 실패하는 주문 이벤트를 재처리하면서 정상 이벤트도 제때 처리해야 한다.

- 일시 장애로 재처리가 필요한 이벤트 비율: 전체의 5%
- 최대 허용 소비 지연: 정상 이벤트 30초 이내
- 실패 이벤트 재처리 상한 시간: 10분

## 비교할 선택지

- 현재 컨슈머에서 지연 재시도
- 재시도 토픽으로 분리 후 별도 컨슈머 처리
- 즉시 실패 토픽 격리 후 수동 재처리

## 핵심 용어

- **컨슈머(Consumer)**: Kafka 토픽의 이벤트를 읽어 처리하는 프로그램
- **파티션(Partition)**: 하나의 토픽을 나눈 이벤트 저장 단위
- **재시도 토픽(Retry Topic)**: 재처리 대상 이벤트를 임시로 보관하는 별도 토픽
- **실패 토픽(Dead Letter Topic)**: 처리를 포기한 이벤트를 격리해 기록하는 토픽

## 생각해 볼 관점

- 재시도 지연이 정상 이벤트의 최대 소비 지연에 어떤 영향을 주는가?
- 재시도 토픽을 늘리면 재처리 순서와 파티션별 처리 순서 중 무엇을 우선해야 하는가?
- 실패 원인을 수정한 뒤 실패 이벤트를 얼마나 빠르고 안전하게 다시 투입할 수 있어야 하는가?
