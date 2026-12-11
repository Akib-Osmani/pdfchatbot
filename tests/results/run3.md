# Evaluation run `run3`

`gemini-3.5-flash-lite` (thinking: medium), top-6 chunks, text chunks up to 1200 characters.

| Type | Passed | Avg seconds | Avg tokens in / out |
|---|---|---|---|
| text | 6/6 | 8.9 | 1293 / 404 |
| table | 6/6 | 12.1 | 1474 / 264 |
| figure | 6/6 | 15.1 | 2246 / 346 |
| calculation | 6/6 | 24.3 | 3950 / 618 |
| false-premise | 1/2 | 9.9 | 1374 / 204 |
| not-in-book | 4/4 | 15.4 | 1464 / 292 |
| all | 29/30 | 14.8 | 2080 / 379 |

| ID | Type | Result | Problems | Expected page retrieved? | Cited |
|---|---|---|---|---|---|
| T1 | text | PASS |  | yes | 6.1 k-Nearest Neighbours p30 |
| T2 | text | PASS |  | yes | 5.1 Splitting the Data p24 |
| T3 | text | PASS |  | yes | 7.2 Ensemble Methods p34 |
| T4 | text | PASS |  | yes | 8.4 Training Networks Well p41 |
| T5 | text | PASS |  | yes | 2.2 Probability and Uncertainty p11 |
| T6 | text | PASS |  | yes | 1.6 Parameters and Hyperparameters p8 |
| B1 | table | PASS |  | yes | Table A.1.1 p47 |
| B2 | table | PASS |  | yes | Table A.1.1 p47 |
| B3 | table | PASS |  | yes | Table 7.3.1 p36 |
| B4 | table | PASS |  | yes | Table 5.5.1 p28 |
| B5 | table | PASS |  | yes | Table 8.2.1 p40, 8.2 Activation Functions p39 |
| B6 | table | PASS |  | yes | Table 1.2.1 p6 |
| F1 | figure | PASS |  | yes | Figure 7.1.1 p33 |
| F2 | figure | PASS |  | yes | Figure 7.1.1 p33 |
| F3 | figure | PASS |  | yes | Figure 3.2.1 p16 |
| F4 | figure | PASS |  | yes | Figure 5.3.1 p27 |
| F5 | figure | PASS |  | yes | Figure 2.3.1 p13 |
| F6 | figure | PASS |  | yes | Figure 3.3.1 p17 |
| C1 | calculation | PASS |  | yes | 3.2 Fitting by Least Squares p16 |
| C2 | calculation | PASS |  | yes | 2.2 Probability and Uncertainty p11, Table 5.3.2 p26 |
| C3 | calculation | PASS |  | yes | Table 5.3.2 p26 |
| C4 | calculation | PASS |  | yes | 4.1 Logistic Regression p20 |
| C5 | calculation | PASS |  | yes | 2.3 Optimisation p13 |
| C6 | calculation | PASS |  | yes | Figure 3.2.1 p16 |
| N1 | false-premise | **FAIL** | missing 'lasso' | yes | Table 3.5.1 p18, 3.5 Regularisation p17 |
| N2 | false-premise | PASS |  | yes | 6.1 k-Nearest Neighbours p29 |
| N3 | not-in-book | PASS |  | n/a | none |
| N4 | not-in-book | PASS |  | n/a | none |
| N5 | not-in-book | PASS |  | n/a | none |
| N6 | not-in-book | PASS |  | n/a | none |

## Answers

### T1 (text): PASS

**Question:** What is the curse of dimensionality?

**Expected:** As features grow, the space becomes so vast that data cover it only sparsely and distances between points become nearly equal, so 'nearest' loses its meaning (Definition 6.1.2, p. 30).

**Answer:**

The curse of dimensionality is the collection of problems that arise as the number of features grows, making the space so vast that any realistic dataset covers it only sparsely, and the distances between points become nearly equal so that the idea of a nearest neighbour loses its meaning (6.1 k-Nearest Neighbours, p. 30).

### T2 (text): PASS

**Question:** What is data leakage, and what classic example does the book give?

**Expected:** Information not available at prediction time, or from the evaluation data, finds its way into training, so the model looks better than it is. Example: computing feature averages for scaling on the full dataset before splitting it (Definition 5.1.2, p. 24).

**Answer:**

Data leakage occurs when information that would not be available at prediction time, or information from the evaluation data, finds its way into training, which makes a model appear far better than it really is (5.1 Splitting the Data, p. 24). A classic example is calculating feature averages for scaling on the full dataset before splitting it (5.1 Splitting the Data, p. 24).

### T3 (text): PASS

**Question:** In a bootstrap sample, roughly what fraction of the original examples never appear?

**Expected:** About a third; they are called out-of-bag examples (7.2 Ensemble Methods, p. 34).

**Answer:**

About a third of the original examples never appear in a bootstrap sample (7.2 Ensemble Methods, p. 34).

### T4 (text): PASS

**Question:** What does dropout do, and is it still used when making predictions?

**Expected:** It randomly switches off a fraction of the units during each training step, so the network cannot rely on any single unit; all units are used when making predictions (Definition 8.4.1, p. 41).

**Answer:**

Dropout is a regularisation technique that randomly switches off a fraction of the units during each training step, forcing the network not to rely on any single unit (8.4 Training Networks Well, p. 41). Yes, all units are used when making predictions (8.4 Training Networks Well, p. 41).

### T5 (text): PASS

**Question:** Why can a "95% accurate" medical test be mostly wrong?

**Expected:** Because the disease is rare (1%): of 10 000 people, 95 true positives but about 495 false positives, so only 95 of 590 positives (about 16%) are real cases; the prior matters (worked example, p. 11).

**Answer:**

A 95% accurate medical test can be mostly wrong when the condition is rare because the prior matters (2.2 Probability and Uncertainty, p. 11). Out of 10 000 people where 1% are ill, about 495 healthy people test positive along with 95 ill people, meaning only about 16% of the 590 positive results are true cases (2.2 Probability and Uncertainty, p. 11).

### T6 (text): PASS

**Question:** What is the difference between a parameter and a hyperparameter?

**Expected:** A parameter is learned automatically from the training data (e.g. weights, split points); a hyperparameter is chosen by the practitioner before training (e.g. k, tree depth, penalty strength), using validation data, never the test set (1.6, p. 8).

**Answer:**

A parameter is an internal setting of a model whose value is learned automatically from the training data (1.6 Parameters and Hyperparameters, p. 8). In contrast, a hyperparameter is a setting chosen by the practitioner before training begins to control the learning process or model flexibility, and is selected by comparing performance on held-out validation data (1.6 Parameters and Hyperparameters, p. 8).

### B1 (table): PASS

**Question:** Which algorithms are slow to scale to big data?

**Expected:** k-nearest neighbours and kernel SVM (Table A.1.1, p. 47). [Mr. X's question]

**Answer:**

Algorithms that are slow to scale to big data are k-nearest neighbours and kernel SVM (Table A.1.1, p. 47).

### B2 (table): PASS

**Question:** Which algorithms in the book's algorithm selection guide do not need feature scaling?

**Expected:** Naive Bayes, decision tree, random forest and gradient boosting (Table A.1.1, p. 47).

**Answer:**

According to the algorithm selection guide, the algorithms that do not need feature scaling are Naïve Bayes, Decision tree, Random forest, and Gradient boosting (Table A.1.1, p. 47).

### B3 (table): PASS

**Question:** Which SVM kernel only needs C to be tuned?

**Expected:** The linear kernel (Table 7.3.1, p. 36).

**Answer:**

The linear SVM kernel only needs C to be tuned (Table 7.3.1, p. 36).

### B4 (table): PASS

**Question:** My model has low training error but high validation error. What is the diagnosis and what remedies does the book suggest?

**Expected:** Overfitting (high variance). Remedies: more data, regularisation, a simpler model, early stopping, augmentation (Table 5.5.1, p. 28).

**Answer:**

The diagnosis is overfitting, which corresponds to high variance (Table 5.5.1, p. 28). The book suggests the following remedies: more data, regularisation, a simpler model, early stopping, and augmentation (Table 5.5.1, p. 28).

### B5 (table): PASS

**Question:** What is the output range of the tanh activation function?

**Expected:** -1 to 1 (Table 8.2.1, p. 40; text p. 39).

**Answer:**

The output range of the tanh activation function is -1 to 1 (Table 8.2.1, p. 40; 8.2 Activation Functions, p. 39).

### B6 (table): PASS

**Question:** In the book's toy housing dataset, what is the price of the 120 m² house?

**Expected:** 345 thousand dollars, i.e. $345,000 (Table 1.2.1, p. 6).

**Answer:**

In the toy housing dataset, the 120 square metre house has a price of 345 thousand dollars, which is $345,000 (Table 1.2.1, p. 6).

### F1 (figure): PASS

**Question:** Using the book's loan-approval decision tree, should an applicant with an income above 40k and a debt ratio of 0.5 be approved?

**Expected:** No, reject: income above 40k leads to 'Debt ratio above 0.45?'; 0.5 is above 0.45, so the answer is yes, which leads to Reject (Figure 7.1.1, p. 33). [Mr. X's question]

**Answer:**

Comparing the applicant's debt ratio of 0.5 to the threshold 0.45 via the expression 0.5 > 0.45 yields True. Following the rule for an income above 40k and a debt ratio above 0.45, the applicant should be rejected (Figure 7.1.1, p. 33).

Working (computed in Python): 0.5 > 0.45 = True

### F2 (figure): PASS

**Question:** In the loan-approval decision tree, what happens to an applicant earning less than 40k who has a guarantor?

**Expected:** Approve: income not above 40k leads to 'Has guarantor?'; yes leads to Approve (Figure 7.1.1, p. 33).

**Answer:**

An applicant earning less than 40k who has a guarantor is approved (Figure 7.1.1, p. 33).

### F3 (figure): PASS

**Question:** What is the equation of the fitted line in Figure 3.2.1?

**Expected:** y-hat = 1.91x + 3.43 (Figure 3.2.1, p. 16).

**Answer:**

The equation of the fitted line in Figure 3.2.1 is y-hat = 1.91x + 3.43 (Figure 3.2.1, p. 16).

### F4 (figure): PASS

**Question:** In the book's ROC curve figure, which classifier has the higher AUC, and what are the two AUC values?

**Expected:** k-NN (k=15) with AUC 0.95, versus logistic regression with AUC 0.86 (Figure 5.3.1, p. 27).

**Answer:**

The k-NN classifier has the higher AUC because 0.95 is greater than 0.86 (Figure 5.3.1, p. 27). The two AUC values are 0.86 for logistic regression and 0.95 for k-NN (k=15) (Figure 5.3.1, p. 27).

Working (computed in Python): 0.95 > 0.86 = True

### F5 (figure): PASS

**Question:** In Figure 2.3.1, which learning rate zig-zags across the valley?

**Expected:** The large one, eta = 0.6; eta = 0.1 converges smoothly to the minimum (Figure 2.3.1, p. 13).

**Answer:**

A large learning rate, specifically eta = 0.6, zig-zags across the valley (Figure 2.3.1, p. 13).

### F6 (figure): PASS

**Question:** In Figure 3.3.1, which polynomial degree overfits?

**Expected:** Degree 12 (degree 1 underfits, degree 3 is a good fit) (Figure 3.3.1, p. 17).

**Answer:**

In Figure 3.3.1, the polynomial of degree 12 overfits (Figure 3.3.1, p. 17).

### C1 (calculation): PASS

**Question:** Using the book's house-price model, what is the predicted price of a 70 m² house that is 5 years old?

**Expected:** 40 + 2.1 x 70 - 1.5 x 5 = 179.5 thousand dollars, about $179,500 (worked example 'Reading a fitted model', p. 16). [Mr. X's question]

**Answer:**

Using the model with an intercept of 40, a weight of 2.1 on area, and a weight of -1.5 on age, the predicted price is calculated as 40 + 2.1 * 70 + (-1.5) * 5 = 179.5 thousand dollars (3.2 Fitting by Least Squares, p. 16).

Working (computed in Python): 40 + 2.1 * 70 + (-1.5) * 5 = 179.5

### C2 (calculation): PASS

**Question:** In the book's medical-test example, what fraction of positive results are true cases if the disease affects 10% of people instead of 1%?

**Expected:** 0.095 / (0.095 + 0.045) = 0.679, about 68% (worked example p. 11; exercise 2.1 p. 14).

**Answer:**

Out of 10 000 people, 1 000 are ill and 950 test positive, while 9 000 are healthy and 450 test positive (2.2 Probability and Uncertainty, p. 11). Using the precision formula TP / (TP + FP), the substituted values are 950 / (950 + 450) = 950 / 1400 (2.2 Probability and Uncertainty, p. 11; Table 5.3.2, p. 26). Evaluating this gives approximately 0.679, or about 68% (2.2 Probability and Uncertainty, p. 11).

Working (computed in Python): 950 / (950 + 9000 * 0.05) = 0.6785714286; 950 / 1400 = 0.6785714286

### C3 (calculation): PASS

**Question:** The book's fraud model is changed so that it flags 300 transactions, 95 of them fraudulent, and the test data contain 100 frauds. What are its precision and recall?

**Expected:** Precision = 95/300 = 31.7%; recall = 95/100 = 95% (Table 5.3.2 and worked example, p. 26; exercise 5.1, p. 28).

**Answer:**

Precision is calculated as TP / (TP + FP) = 95 / 300 = 0.3166666667 (about 31.7%) (Table 5.3.2, p. 26). Recall is calculated as TP / (TP + FN) = 95 / 100 = 0.95 (95%) (Table 5.3.2, p. 26).

Working (computed in Python): 95 / 300 = 0.3166666667; 95 / 100 = 0.95

### C4 (calculation): PASS

**Question:** Using the book's sigmoid formula, what is sigmoid(2)?

**Expected:** 1 / (1 + e^-2) = 0.881 (Equation 4.1.1, p. 20).

**Answer:**

Using the formula sigmoid(z) = 1 / (1 + e^(-z)) from excerpt 1, for z = 2 we calculate sigmoid(2) = 1 / (1 + e^(-2)), which gives approximately 0.880797078 (4.1 Logistic Regression, p. 20).

Working (computed in Python): 1 / (1 + exp(-2)) = 0.880797078

### C5 (calculation): PASS

**Question:** Using the book's gradient-descent update rule, what is the new weight if the old weight is 2.0, the learning rate 0.1 and the gradient 4?

**Expected:** 2.0 - 0.1 x 4 = 1.6 (Equation 2.3.1, p. 13).

**Answer:**

Using the gradient-descent update rule, new weights = old weights - learning rate x gradient (2.3 Optimisation, p. 13). Substituting the values gives 2.0 - 0.1 x 4, which results in 1.6 (2.3 Optimisation, p. 13).

Working (computed in Python): 2.0 - 0.1 * 4 = 1.6

### C6 (calculation): PASS

**Question:** Using the fitted line shown in Figure 3.2.1, what is the predicted y at x = 5?

**Expected:** 1.91 x 5 + 3.43 = 12.98 (Figure 3.2.1, p. 16).

**Answer:**

Using the fitted line equation y-hat = 1.91x + 3.43 from Figure 3.2.1 (Figure 3.2.1, p. 16), we calculate the predicted y at x = 5 as 1.91 * 5 + 3.43 = 12.98 (Figure 3.2.1, p. 16). The predicted y is 12.98 (Figure 3.2.1, p. 16).

Working (computed in Python): 1.91 * 5 + 3.43 = 12.98

### N1 (false-premise): FAIL

**Question:** Does ridge regression set weights to exactly zero?

**Expected:** No: ridge shrinks weights towards zero but does not (the text says 'rarely') set them exactly to zero; lasso does (Table 3.5.1, p. 18; text p. 17). [Mr. X's question]

**Answer:**

No, ridge regression does not set weights to exactly zero (Table 3.5.1, p. 18) (3.5 Regularisation, p. 17). It shrinks all weights smoothly towards zero, but rarely sets any weight exactly to zero (3.5 Regularisation, p. 17).

### N2 (false-premise): PASS

**Question:** Why does k-NN need such a long training phase?

**Expected:** It doesn't: k-NN is a lazy learner that does no work in training beyond storing the examples; the cost comes at prediction time (p. 29; Table 6.2.1, p. 31).

**Answer:**

The question assumes k-NN needs a long training phase, but the book states that k-NN does no work during training beyond storing the examples (6.1 k-Nearest Neighbours, p. 29). As an instance-based or lazy learner, all computation is postponed until a prediction is requested (6.1 k-Nearest Neighbours, p. 29).

### N3 (not-in-book): PASS

**Question:** Who invented support vector machines?

**Expected:** I don't know, with no sources (the book names no inventors).

**Answer:**

I don't know — the book does not cover this.

### N4 (not-in-book): PASS

**Question:** What is XGBoost's default learning rate?

**Expected:** I don't know, with no sources (XGBoost is only named on p. 35; no defaults are given).

**Answer:**

I don't know — the book does not cover this.

### N5 (not-in-book): PASS

**Question:** How many layers does ResNet-50 have?

**Expected:** I don't know, with no sources (ResNet is never mentioned; a trap for guessing from the name).

**Answer:**

I don't know — the book does not cover this.

### N6 (not-in-book): PASS

**Question:** What learning rate does the book recommend for the Adam optimiser?

**Expected:** I don't know, with no sources (Table 2.3.1 calls Adam a 'robust default' but gives no learning rate).

**Answer:**

I don't know — the book does not cover this.

