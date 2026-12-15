---
date: 2026-12-16
title: "Spring Boot 결제 서비스의 응답 지연을 줄이기 위해 G1 GC 튜닝, ZGC 전환, 힙 크기 상향 중 어느 선택을 우선해야 할까?"
category: jvm
labels: [jvm, concurrency, observability]
difficulty: 중급
model: "copilot/auto"
---

# Spring Boot 결제 서비스의 응답 지연을 줄이기 위해 G1 GC 튜닝, ZGC 전환, 힙 크기 상향 중 어느 선택을 우선해야 할까?

![분야: jvm · concurrency · observability](https://img.shields.io/badge/%EB%B6%84%EC%95%BC-jvm%20%C2%B7%20concurrency%20%C2%B7%20observability-1D76DB?style=flat-square)

![난이도: 중급](https://img.shields.io/badge/%EB%82%9C%EC%9D%B4%EB%8F%84-%EC%A4%91%EA%B8%89-yellow?style=flat-square)

## 고민 배경

GC 방식과 힙 설정은 처리량뿐 아니라 응답 지연과 인스턴스당 메모리 비용에 직접 영향을 준다. 0년차가 버전이나 자동 튜닝 옵션을 확인하는 수준을 넘어, 워크로드의 대기 시간과 자원 제약을 기준으로 선택을 비교해야 한다.

## 실무 맥락

평균 300 TPS의 결제 요청을 처리하는 Spring Boot 서비스에서 간헐적으로 응답 지연이 발생하고 있다.

- 힙 메모리: 4GB
- GC 정지 시간 예산: P99 기준 50ms
- 애플리케이션 인스턴스당 사용 가능 CPU: 2코어

## 비교할 선택지

- G1 GC 튜닝
- ZGC 전환
- 힙 크기 상향

## 핵심 용어

- **GC(garbage collection)**: 객체가 더 이상 참조되지 않을 때 메모리를 회수하는 JVM 기능이다.
- **Stop-the-world(STW)**: GC가 애플리케이션 스레드의 실행을 잠시 멈추는 구간이다.
- **힙(heap)**: JVM이 객체를 저장하는 메인 메모리 영역이다.
- **할당률(allocation rate)**: 애플리케이션이 초당 힙에 새 객체를 생성해 차지하는 메모리 양이다.

## 생각해 볼 관점

- 현재 지연의 대부분이 할당률과 빈번한 GC에서 발생한다면 힙 크기만 키우는 방법이 임시 해결책에 머물 수 있을까?
- GC 정지 시간 예산을 지키는 데 필요한 CPU와 메모리 여유는 처리량과 배포 비용 중 어느 것을 포기해서 확보할 수 있을까?
- 서비스가 갑자기 트래픽을 줄이거나 런타임 버전을 낮출 때 선택한 GC 방식은 예상대로 동작할까?
