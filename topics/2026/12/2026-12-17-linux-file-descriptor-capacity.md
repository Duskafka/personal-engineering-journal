---
date: 2026-12-17
title: "Spring 서비스에서 소켓과 파일이 늘어 Linux 파일 디스크립터가 부족해질 때, 프로세스 상한을 높일지 연결 수를 제한할지 재사용을 늘릴지 어떻게 결정할까?"
category: operating-system
labels: [operating-system, network, infra]
difficulty: 중급
model: "copilot/auto"
---

# Spring 서비스에서 소켓과 파일이 늘어 Linux 파일 디스크립터가 부족해질 때, 프로세스 상한을 높일지 연결 수를 제한할지 재사용을 늘릴지 어떻게 결정할까?

![분야: operating-system · network · infra](https://img.shields.io/badge/%EB%B6%84%EC%95%BC-operating--system%20%C2%B7%20network%20%C2%B7%20infra-1D76DB?style=flat-square)

![난이도: 중급](https://img.shields.io/badge/%EB%82%9C%EC%9D%B4%EB%8F%84-%EC%A4%91%EA%B8%89-yellow?style=flat-square)

## 고민 배경

파일 디스크립터는 소켓과 파일을 열 때 프로세스가 사용하는 운영체제 자원이라, 상한에 도달하면 새 연결이나 파일 열기가 실패할 수 있다. 상한을 높이는 것만으로는 자원 사용 증가를 가릴 수 있으므로, 현재 사용량과 피크 상황을 함께 고려해야 한다.

## 실무 맥락

Spring 서비스가 동시에 많은 요청을 처리하면서 외부 서비스 연결과 업로드 파일을 열어 두어 파일 디스크립터 상한에 가까워지고 있다.

- 프로세스 파일 디스크립터 상한: 4,096개
- 피크 동시 소켓 연결: 3,200개
- 피크 동시 개방 파일: 250개

## 비교할 선택지

- 파일 디스크립터 상한 상향
- 동시 연결 수 제한
- 연결 재사용 강화

## 핵심 용어

- **파일 디스크립터(file descriptor)**: 프로세스가 열린 파일이나 소켓을 가리킬 때 사용하는 번호
- **동시 연결(concurrent connection)**: 한 시점에 열려 있는 네트워크 연결의 수
- **연결 재사용(connection reuse)**: 요청마다 연결을 새로 만들지 않고 기존 연결을 여러 번 사용하는 방식

## 생각해 볼 관점

- 피크 시 소켓과 파일 사용량을 어떤 방식으로 계산해야 상한에 필요한 여유를 판단할 수 있을까?
- 상한을 높이는 선택이 문제를 해결하는 경우와 자원 고갈을 늦출 뿐인 경우를 어떻게 구분할까?
- 동시 연결을 제한한다면 파일 디스크립터 부족과 요청 지연 중 어떤 신호를 기준으로 제한 수준을 조정할까?
