# Identify Customer Segments (Arvato / Bertelsmann)

Project 3 ("Identify Customer Segments") of the Udacity **Introduction to Machine Learning with PyTorch** Nanodegree (nd229).

A German mail-order company wants to know which parts of the population are its core customers. Unsupervised learning on demographic data from Bertelsmann Arvato Analytics clusters the general population of Germany (891,221 persons, 85 features) and then maps the company's customers (191,652 persons) onto those clusters.

> **Data:** the AZ Direct / Arvato data are proprietary. Under the project's terms they may be used only inside the Udacity project, and they are **not part of this repository**. The notebook was executed in the Udacity project workspace, and its outputs show only aggregated results (no raw records).

## Pipeline

1. **Missing data:** the missing/unknown codes from `AZDIAS_Feature_Summary.csv` are converted to NaN. 6 columns with more than 30 % missing values are dropped (TITEL_KZ, AGER_TYP, KK_KUNDENTYP, KBA05_BAUMAX, GEBURTSJAHR, ALTER_HH). The 12.5 % of rows with more than 10 missing values are set aside; they differ clearly from the other rows.
2. **Encoding:** OST_WEST_KZ becomes 1/0, and 10 multi-level categoricals are one-hot encoded. Mixed features are split: PRAEGENDE_JUGENDJAHRE into decade and movement, CAMEO_INTL_2015 into wealth and life stage, WOHNLAGE into quality and rural flag, PLZ8_BAUMAX into family-home size and business flag. The result has 131 numeric features, and `clean_data()` reproduces the same steps for any data set.
3. **Transformation:** most-frequent imputation, `StandardScaler`, then PCA, keeping **64 components (85.4 % of the variance)**. The first three components describe wealth and urban density, age and traditional attitudes, and a male vs. female personality profile.
4. **Clustering:** an elbow analysis for k = 2-20 leads to **k-means with 10 clusters**.
5. **Customers:** the customer data go through the same, already fitted pipeline, without re-fitting.

## Result

| | General population | Customers | Ratio |
|---|---:|---:|---:|
| Cluster 3: affluent, older, mostly male green-avantgarde top earners in areas of 1-2 family homes | 6.4 % | 24.6 % | **3.87** |
| Cluster 6: young, mostly female, low-income financial minimalists in dense urban areas | 10.3 % | 0.8 % | **0.08** |
| Rows with many missing values | 12.5 % | 27.4 % | 2.20 |

The company's core customers are affluent, older, environmentally minded and financially active people. Young, low-income city dwellers are hardly reached. The table of all clusters and the discussion are in the notebook.

## Files

| File | Content |
| --- | --- |
| `Identify_Customer_Segments.ipynb` | Completed notebook with all cells executed in the Udacity workspace |
| `Identify_Customer_Segments.html` | HTML report of the executed notebook |

Run with Python 3.10, pandas 2.1, scikit-learn 1.4, matplotlib and seaborn. You need the four data files from the Udacity project workspace in the same folder.
