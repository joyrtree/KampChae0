
# 맺음말: 왜 결국 마할라노비스였나

**목표는 가장 높은 점수가 아니라, 가장 이르면서 감당할 수 있는 경보였다.** 이 과제의 최종 목표는 사이클 시작 직후 이상을 알리면서, 정상 운전변화로 생기는 경보를 현장이 감당할 수준으로 묶는 것이다. 2.2절에서 정리했듯이, 이 목표 아래에서 탐지 점수는 네 조건을 함께 만족해야 했다. (가) 2–4샘플만으로 계산될 것, (나) 정상만으로 기준이 설 것, (다) 값의 크기보다 채널 관계의 어긋남을 볼 것, (라) 같은 입력에 늘 같은 값을 내는 하나의 점수일 것.

**더 복잡한 시도는 실제 자료에서 각각 이 중 하나 이상을 충족하지 못했다.**

- **지도학습은 (나)를 충족하지 못했다.** 배울 수 있는 이상이 한 기록의 7사이클 블록뿐이라, 탐지는 13–15개에 그치고 평가 정상 경보는 4–13건이었다.
- **합성 학습 신경망은 (라)를 충족하지 못했고**, 실제 정상 외에 연구자가 만든 이상의 규칙에도 기대어 경계를 배웠다. 합성 과적합으로 이어지는 경로를 단계마다 막아도 실제 구분은 0.953에 그쳤고(PACE 0.993), 같은 구성도 시드에 따라 약 0.90–0.98로 흔들렸다. 예산을 정확히 지켜야 하는 경보 정책에는 흔들리는 점수가 맞지 않는다.
- **앙상블은 전제가 성립하지 않았다.** 기본 모델들의 미탐이 모두 PACE의 미탐을 포함해 서로 메울 미탐이 없었고, 합집합은 정상 경보만 늘렸다(같은 날 운전변화 8 → 26/176).
- **공분산 변형·실시간 기준 적응·시점 점수 누적**은 한쪽을 얻으면 다른 쪽을 잃었다(탐지 손실 또는 정상 경보 증가).
- **사이클 끝까지 기다리는 판정은 (가)를 내려놓은 경우다.** 2–3개를 더 잡았지만, 판단 중앙값이 2.85초로 늦어져 조기탐지라는 목적 자체를 내려놓아야 했다.

**마할라노비스 거리는 네 조건을 모두 만족한 가장 단순한 점수였다.**

- **(가)·(다) 짧은 관측에서 채널 관계의 어긋남을 바로 잰다.** 처음 2–4샘플의 15특징이 정상의 채널 관계(전류가 클수록 진동도 크다)에서 얼마나 벗어났는지를 한 번에 잰다. 이번 이상 기록은 큰 값보다 관계가 무너진 쪽에 가까웠다(로그–로그 기울기 정상 0.687, 이상 −0.303). 0.1초에서는 단순한 진동 크기 기준도 같은 12개를 잡았지만, 0.2·0.3초로 이어 볼 때 채널 관계를 함께 보는 PACE만 16·18개로 늘었다(진동 RMS·z점수 13·14개). 2샘플에서 공분산이 꽉 차지 않는 문제는 의사역행렬로 다뤘다.
- **(나) 이상 이력 없이 기준이 선다.** 평균과 공분산은 정상 352개로만, 임계값은 검증 정상으로만 정한다.
- **(라) 결정적이고 가볍다.** 난수가 없고 학습 0.0025초, 판정 1회 0.0016 ms다. 점수가 고정돼 있어 세 시점의 임계값 조합 약 150만 개를 전수 확인하며 공동 예산을 정확히 맞출 수 있었고, 같은 결과를 언제든 재현할 수 있다.

**의의.** 이 연구에서 차이를 만든 것은 모델의 크기가 아니라 원리가 맞는 점수와 판단의 설계였다. 점수는 고전적인 마할라노비스 거리 하나다. 이 거리의 원리, 즉 정상이 함께 움직이는 구조에서 얼마나 벗어났는가를 재는 방식이 이상 이력 부족과 관계 붕괴라는 이 데이터의 성질에 맞았다. 그리고 그 원리가 전제하는 것(정해진 관측 단위, 완성된 벡터, 한 번의 판정, 정규분포 가정의 확률)을 네 모듈로 채워(표 2-2), 언제 판단할지(초반 인과 특징·순차 판정), 정상 경보를 얼마나 허용할지(공동 예산·엄격/주의 두 정책), 판단의 근거와 한계를 어떻게 전달할지(정밀도 통일·확률 보정·판단 보류)를 설계해 조기경보 체계로 만들었다. 이상 이력이 적은 제조 설비에서는 복잡한 모델이 기댈 정보 자체가 부족하다. 그럴수록 짧은 관측에서 안정적으로 계산되고 정상만으로 검증할 수 있는 점수를 고른 뒤, 판단 시점과 경보 부담을 설계하는 쪽이 목적에 맞는다. 지도학습, 합성 학습, 앙상블, 여러 개선 후보와의 비교가 이 점을 일관되게 가리켰다.

**한계와 다음 단계.** 이 결론은 이상 기록 1개에 대한 회고적 비교에서 얻은 것이고, 전류 특징의 기여에는 두 기록의 수집 조건 차이가 섞여 있을 수 있다. 새 고장 기록에서의 검증, 며칠 단위 실시간 운영에서의 시간당 경보 확인, 그리고 0.3초 안에서 구분되지 않은 공통 미탐의 보완(다음 사이클 재판정, 더 긴 관측)이 후속 과제다.

> 본 연구는 이상 사례가 적다는 제약을 무시한 채 높은 정확도만 좇지 않았다. 원자료를 진단하고 여러 확장 시도를 실제 자료로 되돌려 확인하면서, 초반 판단과 경보 부담을 함께 설계하는 PACE를 선택했다.

# 참고문헌

1. P. C. Mahalanobis, “On the generalized distance in statistics,” *Proceedings of the National Institute of Sciences of India*, 2(1), 49–55, 1936.
2. J. Platt, “Probabilistic outputs for support vector machines and comparisons to regularized likelihood methods,” *Advances in Large Margin Classifiers*, MIT Press, 1999.
3. G. W. Brier, “Verification of forecasts expressed in terms of probability,” *Monthly Weather Review*, 78(1), 1–3, 1950.
4. F. T. Liu, K. M. Ting, Z.-H. Zhou, “Isolation Forest,” *IEEE ICDM*, 2008.
5. P. J. Rousseeuw, K. Van Driessen, “A fast algorithm for the minimum covariance determinant estimator,” *Technometrics*, 41(3), 1999.
6. O. Ledoit, M. Wolf, “A well-conditioned estimator for large-dimensional covariance matrices,” *Journal of Multivariate Analysis*, 88(2), 2004.
7. J. Nam et al., “Learning from Failure: Training Debiased Classifier from Biased Classifier,” *NeurIPS*, 2020. 공개 코드 github.com/alinlab/LfF.
8. CAPMix, arXiv:2509.06419. 공개 코드 github.com/alsike22/CAPMix.
9. IMPACT, arXiv:2603.29183. 공개 코드 github.com/mala-lab/IMPACT.
10. ANSI/ISA-18.2-2016, *Management of Alarm Systems for the Process Industries*, International Society of Automation, 2016.
11. J. Wang, F. Yang, T. Chen, S. L. Shah, “An overview of industrial alarm systems: main causes for alarm overloading, research status, and open problems,” *IEEE Transactions on Automation Science and Engineering*, 13(2), 1045–1060, 2016.
12. N. A. Adnan, I. Izadi, T. Chen, “Computing detection delays in industrial alarm systems,” *Proceedings of the American Control Conference*, 2011.
13. H. Hotelling, “Multivariate quality control, illustrated by the air testing of sample bombsights,” in C. Eisenhart, M. W. Hastay, W. A. Wallis (eds.), *Techniques of Statistical Analysis*, McGraw-Hill, New York, 111–184, 1947.
14. J. Audibert, P. Michiardi, F. Guyard, S. Marti, M. A. Zuluaga, “Do deep neural networks contribute to multivariate time series anomaly detection?” *Pattern Recognition*, 132, 108945, 2022.
15. S. Schmidl, P. Wenig, T. Papenbrock, “Anomaly detection in time series: a comprehensive evaluation,” *Proceedings of the VLDB Endowment*, 15(9), 1779–1797, 2022.
