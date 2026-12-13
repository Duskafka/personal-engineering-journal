---
date: 2026-12-13
title: "인기 상품 상세 캐시가 만료될 때 원본 조회 폭주를 막기 위해 어떤 갱신 방식을 선택할까?"
category: cache
labels: [cache, spring, concurrency]
difficulty: 중급
model: "copilot/auto"
---

# 인기 상품 상세 캐시가 만료될 때 원본 조회 폭주를 막기 위해 어떤 갱신 방식을 선택할까?

![분야: cache · spring · concurrency](https://img.shields.io/badge/%EB%B6%84%EC%95%BC-cache%20%C2%B7%20spring%20%C2%B7%20concurrency-1D76DB?style=flat-square)

![난이도: 중급](https://img.shields.io/badge/%EB%82%9C%EC%9D%B4%EB%8F%84-%EC%A4%91%EA%B8%89-yellow?style=flat-square)

## 고민 배경

캐시 만료가 여러 요청에 동시에 관측되면 데이터베이스 조회가 집중되어 응답 지연과 장애가 발생할 수 있다. 갱신 방식은 응답 지연 허용 범위와 데이터 최신성에 따라 달라진다.

## 실무 맥락

Spring Boot 상품 서비스의 인기 상품 상세 캐시가 TTL 만료 직후 대량의 동일 요청을 받으며, 캐시 미스 요청이 데이터베이스 조회로 이어지는 상황이다.

- 동시 캐시 미스 요청: 초당 100건
- 캐시 갱신에 필요한 데이터베이스 조회 시간: 800ms
- 허용 가능한 데이터 최신성 지연: 5초

## 비교할 선택지

- 분산 락(Distributed Lock)
- 확률적 조기 갱신
- 만료 전 데이터 임시 제공

## 핵심 용어

- **캐시 스탬피드(Cache Stampede)**: 여러 요청이 동시에 캐시 미스를 인지해 원본 저장소에 집중 조회하는 현상
- **TTL(Time To Live)**: 캐시 데이터가 유효하다고 판단되는 보관 기간
- **분산 락(Distributed Lock)**: 여러 애플리케이션 인스턴스가 동일한 갱신 작업을 동시에 수행하지 않도록 조율하는 방식

## 생각해 볼 관점

- 락 획득에 실패한 요청은 기다림과 즉시 응답 실패 중 어느 방식이 더 적절한가?
- 조기 갱신이 실패하면 오래된 캐시 데이터를 몇 초 더 제공해도 되는가?
- 상품 재고나 가격처럼 최신성이 중요한 필드가 일부라도 있으면 어떤 데이터까지 갱신 범위에 포함해야 하는가?
