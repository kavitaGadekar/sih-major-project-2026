import pandas as pd
from sklearn.linear_model import LogisticRegression

# Load dataset
df = pd.read_csv("scholarship_data.csv")

X = df[['income','marks','attendance']]
y = df['result']

model = LogisticRegression()
model.fit(X, y)

def predict_scholarship(income, marks, attendance):
    result = model.predict([[income, marks, attendance]])
    return "Eligible" if result[0] == 1 else "Not Eligible"