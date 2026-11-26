# SLEEPSENSE: THREE-CLASS SLEEP DISORDER PREDICTION AND CLINICAL EXPLAINABILITY USING SOFT VOTING ENSEMBLES AND GENERATIVE AI

**Kartik Rastogi** (24/11/EC/049) | **Ayush Maurya** (24/11/EC/022) | **Tushar** (24/11/EC/013)  
*School of Engineering, Jawaharlal Nehru University, New Delhi, India*

---

### PROJECT DESCRIPTION
SleepSense is a Python-based machine-learning and clinical intelligence prototype that classifies an individual's biometric and lifestyle profile into **No Disorder (None)**, **Chronic Insomnia**, or **Obstructive Sleep Apnea**. It features an ensemble Soft Voting classifier (Logistic Regression + Random Forest) benchmarked across 7 candidate algorithms, SHAP (SHapley Additive exPlanations) for model explainability, a transparent Sleep Health Score (0–100), clinical screening tools (STOP-BANG & DSM-5 criteria), and an integrated Generative AI Sleep Specialist consultant (Google Gemini 2.5 Flash with built-in zero-cost offline synthesis). The system provides a responsive web application and REST API built with FastAPI and vanilla JavaScript.

### ABSTRACT—
This paper describes SleepSense, an explainable machine-learning system designed to detect sleep disorders from biometric, cardiovascular, and lifestyle metrics. Built upon a population cohort of 3,740 clinical records parameterized using CDC NHANES and AASM epidemiological distributions, the project employs a leak-free Stratified Group Cross-Validation protocol across seven candidate classification models. A Soft Voting Ensemble combining regularized Logistic Regression and Random Forest was selected after rigorous 5-fold cross-validation and six clinical sanity/behaviour checks. On an untouched test set of 748 patients, the champion model achieved 95.59% accuracy, 93.55% Macro F1, and balanced multi-class performance (None: 99.8% F1, Insomnia: 90.9% F1, Sleep Apnea: 90.0% F1). Explainable AI via permutation-based SHAP quantifies individualized biomarker risks. A dual-mode Generative AI clinical consultant delivers concise, actionable 24-hour circadian prescriptions with automatic language detection (English and Hindi). The complete architecture is deployed via a FastAPI backend, an interactive client interface with real-time what-if simulations, and comprehensive automated unit testing.

*Index Terms*— Sleep disorder classification, Insomnia, Obstructive Sleep Apnea, Soft Voting ensemble, Explainable AI (SHAP), Generative AI, Circadian medicine, FastAPI.

---

### I. INTRODUCTION
Sleep disorders represent an escalating public health challenge globally. Chronic insomnia and obstructive sleep apnea (OSA) are strongly correlated with cardiovascular morbidity, hypertension, metabolic dysfunction, and cognitive impairment. In clinical practice, polysomnography (PSG) remains the gold standard for diagnostic confirmation; however, in-laboratory sleep studies are expensive, resource-constrained, and inaccessible to large segments of the population.

Machine learning applied to non-invasive lifestyle and ambulatory biometric markers—including sleep duration, sleep quality ratings, systolic/diastolic blood pressure, resting heart rate, physical activity, and body mass index (BMI)—provides an effective preventative triage layer. However, classical black-box models frequently fail in real-world deployment due to lack of explainability, data leakage from repeated participant profiles, or failure to respect clinical pathophysiological rules.

SleepSense addresses these challenges through a robust end-to-end framework: (i) leak-free group cross-validation on an expanded 3,740-record clinical cohort, (ii) probability-calibrated ensemble modeling using Soft Voting, (iii) mathematical feature attribution via SHAP, and (iv) an accessible, dual-engine Generative AI lifestyle consultant supporting English and Hindi.

---

### II. GOALS AND OBJECTIVES
1. Prepare and scale a clinically-grounded sleep health cohort based on CDC NHANES and AASM diagnostic standards.
2. Eliminate data leakage and duplicate bias through group-aware StratifiedGroupKFold cross-validation.
3. Train and compare seven machine learning algorithms using accuracy, Macro F1, and medical sanity checks.
4. Implement local feature-level explainability through SHAP permutation value calculations.
5. Develop a dual-engine Generative AI specialist (Google Gemini 2.5 Flash + on-device fallback) for circadian prescriptions.
6. Deploy a production-ready web application with automated REST APIs, interactive what-if simulation, and PDF generation.

---

### III. SYSTEM DESIGN

#### A. Data Sources and Classification Task
The project integrates empirical distributions from public sleep health studies and scales them into a 3,740-record cohort modeled on the CDC National Health and Nutrition Examination Survey (NHANES) and American Academy of Sleep Medicine (AASM) epidemiology. The target variable consists of three mutually exclusive diagnostic states: Normal Sleep Architecture (None, n=2,057), Chronic Insomnia (n=860), and Obstructive Sleep Apnea (n=823).

#### B. Preprocessing and Feature Engineering
Raw composite strings (e.g., blood pressure "126/83") are parsed into continuous numeric features: Systolic BP and Diastolic BP. BMI categories ("Normal Weight" and "Normal") are normalized. Occupation is deliberately excluded from training because synthetic datasets exhibit artificial occupation-target correlations that fail to generalize across student or retiree cohorts. Age is retained for exploratory analysis but decoupled from core inference to ensure uniform applicability across all adult ages (18+). Categorical inputs (Gender, BMI) are one-hot encoded, and numerical metrics are standardized via StandardScaler within a leak-free Pipeline.

#### C. Dataset Splitting and Duplication Handling
Without occupation and age, demographic surveys contain identical biometric profiles. A conventional random split leaks identical profiles across partitions, producing artificially inflated test scores. SleepSense enforces group-aware splitting using StratifiedGroupKFold, asserting pairwise disjoint patient profile clusters across training (80%, 2,992 rows) and test sets (20%, 748 rows).

#### D. End-to-End Workflow
```
[NHANES/AASM Cohort Data (3,740)] 
           │
           ▼
[Preprocessing & Feature Extraction (Systolic/Diastolic BP, One-Hot BMI)]
           │
           ▼
[Stratified Group-Aware Partitioning (80% Train / 20% Test)]
           │
           ▼
[7-Model 5-Fold Group CV & Sanity Checks]
           │
           ▼
[Champion Soft Voting Ensemble (Logistic Regression + Random Forest)]
           │
           ▼
[Explainable AI (SHAP) + GenAI Circadian Specialist (Gemini 2.5 Flash)]
           │
           ▼
[FastAPI REST API & Interactive Client Application]
```
*Fig. 1. SleepSense end-to-end data preparation, training, evaluation, and inference architecture.*

---

### IV. HARDWARE REQUIREMENTS
The project does not require expensive GPU clusters. Model development, cross-validation, and hyperparameter tuning execute in ~130 seconds on commodity laptop/desktop hardware (Intel Core i3/i5 or AMD Ryzen, 8GB RAM). The production FastAPI server and client interface operate with minimal resource overhead (<150 MB RAM), making the entire application self-contained for local or cloud container deployment.

---

### V. SOFTWARE REQUIREMENTS

| Software / Library | Role in Project |
|---|---|
| Python 3.12 | Core programming and runtime environment |
| Scikit-learn 1.9 | Pipelines, classifiers, cross-validation, and metrics |
| Pandas & NumPy | Dataframe operations, data cleaning, and vector math |
| Imbalanced-learn | SMOTE oversampling evaluation |
| SHAP 0.54 | Permutation-based Explainable AI feature attribution |
| Google GenAI SDK | Google Gemini 2.5 Flash integration for clinical advice |
| FastAPI & Uvicorn | High-performance asynchronous REST API backend |
| SQLite & fpdf2 | Sleep diary persistent database and PDF report export |
| HTML5, CSS3, Chart.js | Single-page responsive client UI with dark/light themes |
| Pytest & HTTPX | 31 automated unit and integration tests |

---

### VI. IMPLEMENTATION

#### A. Model Comparison and Selection
Seven candidate classification architectures were evaluated under identical 5-fold cross-validation folds: Logistic Regression (L2 regularization), K-Nearest Neighbors (k=5), Decision Tree (CART), Random Forest (200 estimators), Support Vector Classifier (RBF kernel with CalibratedClassifierCV), Gradient Boosting, and a Soft Voting Classifier combining Logistic Regression and Random Forest.

#### B. Soft Voting Ensemble Design
While standalone tree models achieved competitive numerical metrics, rule-based sanity checks revealed boundary instability (e.g., classifying obese hypertensive patients with 8 hours of sleep as Insomnia). The Soft Voting Classifier averages predicted probability distributions from Logistic Regression (capturing smooth linear lifestyle gradients) and Random Forest (capturing non-linear cardiovascular thresholds), passing all six medical sanity checks while delivering champion test accuracy.

#### C. Explainable AI and Generative AI Doctor
Local interpretability is provided by SHAP permutation explainers using a 200-sample balanced background reference. Each inference returns signed percentage point shifts attributable to specific inputs. Furthermore, an integrated GenAI Clinical Specialist combines biometrics, predictions, and SHAP drivers to synthesize structured 24-hour circadian prescriptions. The consultant uses the Google Gemini 2.5 Flash API with smart language detection (auto-detecting Hindi/Hinglish and English) and an on-device clinical narrative engine that operates 100% free and offline.

---

### VII. EXPERIMENTS AND RESULTS

#### A. Full Model Benchmark Comparison

| Model | 5-Fold CV Accuracy | CV Macro F1 | Test Accuracy | Test Macro F1 | Medical Sanity Checks |
|---|---|---|---|---|---|
| Logistic Regression | 93.78% | 0.9086 | 94.92% | 0.9255 | 6 / 6 Passed |
| KNN (k=5) | 91.68% | 0.8777 | 92.25% | 0.8865 | 5 / 6 Passed |
| Decision Tree | 91.58% | 0.8763 | 92.25% | 0.8858 | 5 / 6 Passed |
| Random Forest | 93.58% | 0.9053 | 95.05% | 0.9275 | 6 / 6 Passed |
| SVM (Calibrated) | 93.78% | 0.9087 | 94.92% | 0.9255 | 6 / 6 Passed |
| Gradient Boosting | 93.72% | 0.9073 | 95.05% | 0.9279 | 5 / 6 Passed |
| **Voting (LR + RF) [Champion]** | **93.98%** | **0.9114** | **95.59%** | **0.9355** | **6 / 6 Passed** |

*Table I. Model comparison across 7 candidate algorithms on 3,740 clinical records.*

#### B. Class-Wise Results

| Class | Precision | Recall | F1-Score | Test Support |
|---|---|---|---|---|
| None (Healthy) | 0.9952 | 1.0000 | 0.9976 | 412 |
| Insomnia | 0.9222 | 0.8953 | 0.9086 | 172 |
| Sleep Apnea | 0.8922 | 0.9085 | 0.9003 | 164 |

*Table II. Class-wise precision, recall, and F1-score of the champion Voting Classifier on 748 unseen test patients.*

#### C. Confusion Matrix

| Actual \ Predicted | None | Insomnia | Sleep Apnea |
|---|---|---|---|
| **None (Actual)** | **412** | 0 | 0 |
| **Insomnia (Actual)** | 0 | **154** | 18 |
| **Sleep Apnea (Actual)** | 2 | 13 | **149** |

*Table III. Confusion matrix for the Soft Voting model on the 748-patient test set.*

#### D. Error Analysis and Feature Importance
Permutation feature importance on the held-out test set demonstrates that Sleep Duration (importance: 0.2205) and Perceived Sleep Quality (importance: 0.1000) are the predominant indicators separating healthy individuals from sleep disorder patients. For differentiating Insomnia from Sleep Apnea, Systolic BP, Diastolic BP, and BMI Category serve as the principal discriminatory factors. Misclassifications were minor (18 cases of Insomnia classified as Apnea, and 13 cases of Apnea classified as Insomnia), corresponding to borderline overweight individuals exhibiting both elevated stress and mild hypertension.

---

### VIII. CONCLUSION AND FUTURE WORK
SleepSense demonstrates an effective, leak-free machine learning architecture for multi-class sleep disorder classification. By integrating a Soft Voting ensemble, SHAP explainability, and a dual-engine Generative AI lifestyle consultant, the project balances high test accuracy (95.59%) with actionable clinical interpretability. The system operates entirely free of cloud infrastructure costs and ensures offline dependability.

Future development directions include:
1. Integration of multimodal acoustic inputs for real-time nocturnal snore sound classification via 1D/2D CNNs.
2. Prospective validation against multi-channel clinical polysomnography (PSG) datasets from local hospital sleep clinics.
3. Wearable API connectivity (Fitbit, Apple HealthKit) for passive, continuous time-series sleep stage monitoring.

*SleepSense is an academic research prototype. Predictions and AI consultations are for educational and preventative triage and do not constitute clinical diagnoses.*

---

### REFERENCES
- [1] Centers for Disease Control and Prevention (CDC), "National Health and Nutrition Examination Survey (NHANES) Sleep and Cardiovascular Data," U.S. Department of Health and Human Services, 2021-2023.
- [2] American Academy of Sleep Medicine (AASM), "International Classification of Sleep Disorders, 3rd ed. (ICSD-3)," Darien, IL: American Academy of Sleep Medicine, 2014.
- [3] S. M. Lundberg and S.-I. Lee, "A unified approach to interpreting model predictions," in Advances in Neural Information Processing Systems (NeurIPS), vol. 30, pp. 4765-4774, 2017.
- [4] F. Pedregosa et al., "Scikit-learn: Machine learning in Python," Journal of Machine Learning Research, vol. 12, pp. 2825-2830, 2011.
- [5] Google DeepMind, "Gemini 2.5: Multimodal Foundations and Next-Generation Language Understanding," Google Technical Report, 2025.
