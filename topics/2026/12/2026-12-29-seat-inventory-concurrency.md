---
date: 2026-12-29
title: "한정 수량 신청을 처리할 때 초과 판매를 막으면서 경합과 재시도 비용을 감당하려면 어떤 데이터베이스 동시성 제어 방식을 선택해야 할까?"
category: database
labels: [database, concurrency]
difficulty: 중급
model: "copilot/auto"
---

# 한정 수량 신청을 처리할 때 초과 판매를 막으면서 경합과 재시도 비용을 감당하려면 어떤 데이터베이스 동시성 제어 방식을 선택해야 할까?

![분야: database · concurrency](https://img.shields.io/badge/%EB%B6%84%EC%95%BC-database%20%C2%B7%20concurrency-1D76DB?style=flat-square)

![난이도: 중급](https://img.shields.io/badge/%EB%82%9C%EC%9D%B4%EB%8F%84-%EC%A4%91%EA%B8%89-yellow?style=flat-square)

## 고민 배경

여러 요청이 같은 재고를 동시에 차감하면 단순 조회 후 수정만으로는 남은 수량보다 많이 판매될 수 있습니다. 데이터베이스가 제공하는 동시성 제어 방식마다 경합 처리와 실패 복구 방법이 달라, 실제 요청량과 허용 지연을 함께 고려해야 합니다.

## 실무 맥락

Spring Boot 신청 서비스에서 마지막 남은 좌석을 여러 요청이 동시에 신청할 수 있어 좌석 수량을 안전하게 차감할 방식을 정해야 합니다.

- 동시 신청 요청: 40건
- 신청 처리 응답 제한: 300밀리초

## 비교할 선택지

- 조건부 UPDATE
- SELECT ... FOR UPDATE
- SERIALIZABLE 트랜잭션

## 핵심 용어

- **조건부 UPDATE**: 조건을 만족할 때만 한 SQL 문으로 데이터를 변경하는 방식
- **비관적 락(pessimistic lock)**: 변경 충돌을 막기 위해 먼저 데이터에 잠금을 거는 방식
- **직렬화 실패(serialization failure)**: 동시 트랜잭션의 결과가 순차 실행과 같도록 처리될 수 없어 트랜잭션이 실패한 상태

## 생각해 볼 관점

- 선택한 방식에서 경합으로 요청이 실패하면 재시도 횟수와 응답 지연을 어떻게 제한할까?
- 좌석이 여러 종류의 좌석 행에 분산될 때 잠금 범위가 처리량에 어떤 영향을 줄까?
- MySQL과 PostgreSQL에서 같은 방식으로 구현할 때 격리 수준과 실패 처리의 차이를 어떻게 확인할까?
