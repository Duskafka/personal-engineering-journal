---
date: 2027-01-02
title: "Spring Boot 배치 변환에서 힙 할당이 급증할 때 GC 변경 대신 어떤 임시 객체 처리 방식으로 전환해야 하는가?"
category: jvm
labels: [jvm, java, concurrency]
difficulty: 중급
model: "copilot/auto"
---

# Spring Boot 배치 변환에서 힙 할당이 급증할 때 GC 변경 대신 어떤 임시 객체 처리 방식으로 전환해야 하는가?

![분야: jvm · java · concurrency](https://img.shields.io/badge/%EB%B6%84%EC%95%BC-jvm%20%C2%B7%20java%20%C2%B7%20concurrency-1D76DB?style=flat-square)

![난이도: 중급](https://img.shields.io/badge/%EB%82%9C%EC%9D%B4%EB%8F%84-%EC%A4%91%EA%B8%89-yellow?style=flat-square)

## 고민 배경

응답 지연이 커질 때 GC만 교체하면 할당 비용과 객체 수명 문제를 해결하지 못할 수 있다. 임시 객체의 생성 위치와 생존 기간을 코드 구조에 맞춰 조정하면 힙 사용량과 지연을 함께 다룰 수 있다.

## 실무 맥락

Spring Boot 배치 변환에서 한 번에 생성되는 매핑용 DTO가 요청 처리 후 곧바로 버려져서 젊은 세대의 할당량이 불필요하게 높아지는 상황이다.

- 한 요청당 변환 건수: 5,000건
- 동시 처리 요청 수: 2개
- 여유 히프 용량: 512MB

## 비교할 선택지

- 요청 단위 객체 풀 재사용
- 스트리밍 기반 즉시 변환
- 불변 DTO 재생성과 가비지 컬렉션 유지

## 핵심 용어

- **젊은 세대(Young Generation)**: 짧게 살아남는 객체가 우선 배치되는 JVM 힙 영역
- **객체 풀링(Object Pooling)**: 임시 객체를 즉시 폐기하지 않고 재사용하도록 보관하는 방식
- **탈출 분석(Escape Analysis)**: JVM이 객체가 메서드 밖으로 전달되는지 분석해 할당을 최적화하는 기능

## 생각해 볼 관점

- 프로파일링에서 할당량이 가장 큰 메서드와 공유되거나 재사용되면 안 되는 객체가 무엇인가?
- 동시 요청이 두 배로 늘어도 객체 풀과 재사용 상태가 예측 가능하게 동작하는가?
- 할당량과 지연을 줄였을 때 코드 복잡성과 가독성을 수용할 수 있는가?
