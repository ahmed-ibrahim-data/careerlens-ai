# CareerLens AI – ML model (جاهز للتقييم)

## التشغيل
```
pip install -r requirements.txt
python train_evaluate.py --data data/train-00000-of-00001.parquet   # ~11 دقيقة على CPU واحد
python -m app.server                                                 # تجربة الموديل من الموقع http://localhost:8000
```
النتايج في `outputs/` (metrics.json, test_results.csv, validation_results.csv, retrieval_results.csv, classification_report.csv, confusion_matrix.png, f1_per_class.png, cv_classifier.joblib). الأرقام ثابتة (seed=42).

## الداتا ولماذا اخترناها
- إعلانات وظايف حقيقية (141,897 إعلان، إنجليزي، 2020–2023، ~10.9 ألف شركة)، مش AI-generated. التصنيف الهدف = عمود `Primary Keyword` (45 مجال).
- بعد التنظيف: شلنا إعلانات أقل من 20 كلمة، المكرر، و4 تصنيفات فيها إعلان واحد بس (Block-chain, SAP, React, Product Owner) → **141,886 إعلان، 41 تصنيف**. أكبر تصنيف JavaScript (17,902) وأصغر Rust (151) = عدم توازن 118×.
- المبرر: نفس مجال المشروع (نصوص وظيفية + مهارات)، حجم كبير، وفيه labels جاهزة.
- **Limitations (اذكروها بصراحة):** الموديل متدرب على إعلانات مش CVs (domain shift)، التصنيفات من الموقع نفسه وفيها تداخل (JavaScript/Node.js، QA/QA Automation)، وتصنيف "Other" غامض.

## الخطوات
1. تنظيف نص stateless (lowercase، شيل روابط/إيميلات، نحافظ على c++, c#, .net, node.js, ci/cd). النص = العنوان + الوصف. اسم الشركة والتاريخ **مش** features.
2. حذف المكرر **قبل** التقسيم.
3. تقسيم Stratified **ومجمّع حسب الشركة** (StratifiedGroupKFold): train 101,260 / val 20,272 / test 20,354، ومفيش شركة في أكتر من جزء (assert في الكود).
4. TF-IDF (unigrams، sublinear tf، min_df=5، max_df=0.8) متدرّب على train فقط.
5. اختيار الموديل على الـ validation فقط، والـ test اتلمس مرة واحدة في الآخر.
6. Baselines: (1) Majority class، (2) Keyword overlap (اللي في البروبوزال).
7. الموديلات: ComplementNB، SGD logistic regression، LinearSVC (C=0.1, 0.5). النهائي = **TF-IDF + SGD logistic regression** (أعلى macro-F1 على validation، وبيدّي probabilities وcoefficients تتفسر).

## نتايج التصنيف
Validation (اختيار الموديل):

| الموديل | Acc | Macro-F1 | Top-3 |
|---|---|---|---|
| Majority | 0.126 | 0.006 | 0.185 |
| Keyword overlap | 0.512 | 0.452 | 0.746 |
| ComplementNB | 0.702 | 0.506 | 0.896 |
| **SGD logistic** | 0.797 | **0.706** | 0.937 |
| LinearSVC C=0.1 / 0.5 | 0.796 / 0.797 | 0.703 / 0.704 | 0.928 / 0.925 |

Test (مرة واحدة):

| الموديل | Acc | Macro-F1 | Weighted-F1 | Top-3 |
|---|---|---|---|---|
| Majority | 0.126 | 0.005 | 0.028 | 0.184 |
| Keyword overlap | 0.500 | 0.440 | 0.517 | 0.732 |
| **TF-IDF + SGD logistic** | **0.795** | **0.694** (95% CI 0.685–0.704) | 0.794 | **0.935** |

**التفسير:** الموديل أفضل من الـ keyword baseline بحوالي 25 نقطة Macro-F1. استخدمنا Macro-F1 كمقياس رئيسي عشان الفئات غير متوازنة (الـ Accuracy لوحده بيخبي الفئات الصغيرة؛ الـ Majority عنده Accuracy 12.6% وMacro-F1 صفر تقريبًا). الـ Top-3 = 93.5% يعني المجال الصح تقريبًا دايمًا ضمن أول 3 اقتراحات، وده هو الاستخدام الفعلي في الـ UI.
- أقوى مجالات (F1): Design 0.92، Ruby 0.91، DevOps 0.90، Java 0.89، .NET 0.89.
- أضعف: Salesforce 0.32، Technical Writing 0.33، Recruiter 0.35، Data Analyst 0.37، Other 0.39.
- أكتر أخطاء (عدد في الـ test): JavaScript→Node.js 155، QA Automation→QA 93، JavaScript→PHP 92، Other→Marketing 76، Recruiter→HR 57، Marketing→SEO 47. الأخطاء منطقية: تصنيفات متداخلة فعلًا مش عشوائية.
- أهم كلمات: Android (kotlin, jetpack)، .NET (wpf, xamarin, entity)، C++ (qt, embedded, stl). الموديل بيتعلم مصطلحات المجال مش ضجيج.

## تجربة الـ leakage (ليه قسّمنا حسب الشركة)
نفس الموديل بالظبط، التقسيم بس هو اللي اختلف:
- تقسيم عشوائي: Macro-F1 0.709، **97.3%** من إعلانات الـ test شركتها موجودة في الـ train، و**5.9%** منها ليها نسخة شبه مطابقة (cosine ≥ 0.9) في الـ train.
- تقسيم حسب الشركة (اللي اعتمدناه): Macro-F1 0.694، نسخ شبه مطابقة **0.6%**.
- الفرق في F1 صغير (~1.6 نقطة) لكن التقسيم العشوائي بيسرّب إعلانات الشركة نفسها، فاخترنا الأكثر تحفظًا.

## تقييم المطابقة (Task B – proxy)
الـ query = إعلان من الـ test، والـ pool = إعلانات الـ train، و"relevant" = نفس التصنيف. alpha في الـ hybrid اتضبط على validation (0.3 للنص الكامل، 0.5 للمهارات فقط). 1,500 query. العشوائي = 4.8%.

| الطريقة (query = النص كامل) | P@1 | P@5 | P@10 | NDCG@10 |
|---|---|---|---|---|
| Keyword overlap (baseline) | 0.381 | 0.316 | 0.286 | 0.304 |
| TF-IDF cosine | 0.513 | 0.505 | 0.503 | 0.504 |
| Skill overlap فقط | 0.526 | 0.513 | 0.504 | 0.508 |
| **Hybrid (0.7 cosine + 0.3 skills)** | **0.602** | **0.575** | **0.559** | **0.567** |

| (query = قائمة مهارات فقط، شبه CV) | P@1 | P@5 | P@10 | NDCG@10 |
|---|---|---|---|---|
| Keyword overlap (baseline) | 0.341 | 0.354 | 0.360 | 0.356 |
| TF-IDF cosine | 0.483 | 0.468 | 0.466 | 0.468 |
| Skill overlap فقط | 0.526 | 0.513 | 0.504 | 0.508 |
| **Hybrid (0.5/0.5)** | **0.560** | **0.532** | **0.528** | **0.534** |

الخلاصة: دمج TF-IDF مع تطابق المهارات أحسن من الاتنين لوحدهم ومن الـ keyword baseline. Recall@K مش مستخدم لأن عدد الإعلانات الـ relevant لكل query بالآلاف. **Limitation:** relevance = نفس التصنيف مش حكم بشري.

## أسئلة محتملة
- ليه Macro-F1؟ فئات غير متوازنة. ليه TF-IDF جوه الـ pipeline/على train بس؟ عشان الـ IDF والـ vocabulary ما يشوفوش الـ test. ليه حذف المكرر قبل التقسيم والتقسيم بالشركة؟ نفس الإعلان/الشركة ما يبقاش في الجهتين. ليه حذفنا 4 فئات؟ إعلان واحد مينفعش يتقسم ولا يتقيّم. ليه الدقة مش 100%؟ تصنيفات متداخلة (انظر الأخطاء). ليه SGD مش LinearSVC؟ أعلى Macro-F1 على validation وبيدّي probabilities. قاموس المهارات (`skills.py`) مكتوب يدويًا ومش بيانات تدريب.
