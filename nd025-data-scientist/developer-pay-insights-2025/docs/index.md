---
title: "Where you work beats what you do: what drives developer pay in 2025"
---

![What drives developer pay in 2025?](images/hero.png)

Every developer has wondered whether they are paid fairly, and whether working remotely, joining a bigger company or using AI tools every day would change that. I looked at the **Stack Overflow Developer Survey 2025**, focusing on the 16,390 employed professional developers who reported their yearly pay, and asked five questions.

## 1. How fast does pay grow with experience?

![Median pay by years of experience](images/q1_experience.png)

Experience pays, but mostly early. Across all countries, median pay rises from about **\$32k** for developers with 0–2 years of experience to **\$75k** at 6–10 years, about 2.4 times as much. The next twenty years add only about 46 %. In the USA, pay peaks at around \$174k after 16–20 years. In Germany it levels off near \$95k after about a decade.

## 2. Do remote developers earn more?

![Pay index by work arrangement and experience](images/q2_remote.png)

Yes, though less than the raw numbers suggest. Fully remote developers earn a median of \$94.6k and in-person developers \$50.4k, but remote developers are also more senior and live in richer countries. To compare like with like, I measured pay **relative to each country's median**. With the same experience, remote developers still come out ahead, for example 10 % above the country median vs. 17 % below it at 6–10 years. The exception is beginners: early in a career, hybrid jobs pay best.

## 3. Does using AI tools every day pay off?

![Job satisfaction and pay by AI-tool use](images/q3_ai.png)

Half of all developers now use AI tools daily. Their **job satisfaction is no different** from everyone else's (7.0–7.3 out of 10 in every group). On pay, there is a split. Experienced developers who use AI daily earn more than experienced developers who refuse to, while among beginners daily users earn *less*. AI tools seem to follow good jobs rather than create them.

## 4. Can we predict who earns above the median?

![What the model relies on](images/feature_importance.png)

I trained a machine-learning model to predict whether a developer earns more than the survey median of \$80k. It gets it right for **83 % of developers** it has never seen, and when it says "above the median" it is right 84 % of the time. The model relies overwhelmingly on **country**. Experience comes a distant second, then company size and remote work. Education, age and AI-tool use barely matter once those are known.

## 5. What if...?

![What-if scenarios for a developer in Germany](images/q5_scenario.png)

Take *Alex*, a full-stack developer in Germany with six years of experience, working hybrid at a 100–499 person company. The model gives Alex a **48 %** chance of earning above the median. Moving to a 10,000+ employee company raises this to 81 %, becoming an engineering manager to 73 %, and six more years of experience to 66 %. The same job in the USA would mean **95 %**, and in India **10 %**.

## The takeaway

Where you work shapes your pay more than anything you do. Within a country, the biggest levers are experience in the first decade, the size of your employer and moving into management. Working remotely helps a little. AI tools are now standard equipment, not a pay raise.

*All numbers are correlations from a self-selected survey, not causal effects. The analysis, code and data sources are on [GitHub](https://github.com/davisdsuess/developer-pay-insights-2025).*
