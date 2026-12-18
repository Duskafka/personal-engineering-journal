---
date: 2026-12-18
title: "Spring Boot 서비스가 외부 HTTP 장애를 견뎌야 할 때 재시도 예산과 서킷 브레이커 중 어느 경계를 선택해야 할까?"
category: network
labels: [network, api-design, observability]
difficulty: 중급
model: "copilot/auto"
---

# Spring Boot 서비스가 외부 HTTP 장애를 견뎌야 할 때 재시도 예산과 서킷 브레이커 중 어느 경계를 선택해야 할까?

![분야: network · api-design · observability](https://img.shields.io/badge/%EB%B6%84%EC%95%BC-network%20%C2%B7%20api--design%20%C2%B7%20observability-1D76DB?style=flat-square)

![난이도: 중급](https://img.shields.io/badge/%EB%82%9C%EC%9D%B4%EB%8F%84-%EC%A4%91%EA%B8%89-yellow?style=flat-square)

## 고민 배경

네트워크 오류는 지연과 복구 여부가 일정하지 않아 단순 재시도가 장애를 증폭할 수 있다. 재시도 횟수, 단절 감지, 대기 방식은 외부 서비스 보호와 자원 고갈 방지 사이의 선택을 요구한다.

## 실무 맥락

Spring Boot 주문 서비스가 결제 API를 호출하며 간헐적인 타임아웃과 503 응답을 외부 관문에서 받는 상황이다.

- 서비스 응답 마감 시간: 1초
- 외부 결제 API의 정상 응답 지연: 450ms
- 서킷이 열리는 실패 비율: 연속 10건 중 4건

## 비교할 선택지

- 유한 지수 백오프 재시도
- 서킷 브레이커
- 재시도 없는 빠른 실패

## 핵심 용어

- **서킷 브레이커(circuit breaker)**: 일정 실패가 누적되면 호출을 잠시 차단해 외부와 내부 자원을 보호하는 장치
- **재시도 예산(retry budget)**: 전체 요청 대비 재시도 요청을 제한하는 비율
- **지수 백오프(exponential backoff)**: 재시도마다 대기 시간을 점진적으로 늘리는 방식

## 생각해 볼 관점

- 재시도로 결제 중복이 발생할 수 있을 때 멱등성 키를 적용해야 하는가?
- 인스턴스별 서킷 상태가 서로 달라질 때 어떤 지표로 장애 전역을 판단할 것인가?
- 응답 마감 시간 내 재시도와 실패를 빠르게 반환하는 것 중 어느 지연 손실을 먼저 줄여야 하는가?
