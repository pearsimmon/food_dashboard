import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import streamlit as st

st.set_page_config(page_title="Fruit, Veggie & Grain Explorer", layout="wide")

#data cleaning and filtering
veggie_words = [
    "kale", "lettuce", "spinach", "squash", "carrot", "celery",
    "cucumber", "beet", "broccoli", "tomato", "pepper", "cabbage",
    "onion", "garlic", "zucchini", "cauliflower", "asparagus", "potato", "vegetable", "veggie"
]
# fruit list
fruit_words = [
    "apple", "orange", "banana", "berry", "berries", "strawberry",
    "blueberry", "raspberry", "mango", "pineapple", "grape", "peach",
    "pear", "cherry", "melon", "watermelon", "lemon", "lime", "fruit"
]

#function for categorizing fruits + veggies
def group_category(row):
    cat = str(row["food_category"]).lower() if pd.notna(row["food_category"]) else ""
    name = str(row["food_name"]).lower() if pd.notna(row["food_name"]) else ""

    # if food_category contains both fruit and vegetable, check food_name for veggie or fruit words
    if "fruit" in cat and "vegetable" in cat:
        has_veggie = any(word in name for word in veggie_words)
        has_fruit = any(word in name for word in fruit_words)
        if has_veggie and not has_fruit:
            return "Veggie"
        elif has_fruit and not has_veggie:
            return "Fruit"

    if "fruit" in cat:
        return "Fruit"
    elif "vegetable" in cat:
        return "Veggie"
    elif "grain" in cat:
        return "Grain"
    else:
        return "Other"

numeric_vals = [
    "calories", "protein_g", "carbs_g", "fat_g", "fiber_g",
    "sugar_g", "sodium_mg", "iron_mg", "calcium_mg", "vitamin_c_mg", "cholesterol_mg"
]


@st.cache_data
def load_and_clean(file):
    df_comprehensive = pd.read_csv(file)

    #only fruits, vegetables, and grains
    df_filtered_comp = df_comprehensive[df_comprehensive['food_type'].isin(['Fruits', 'Vegetables', 'Grains'])]
    df_filtered_common = df_filtered_comp[df_filtered_comp['food_category'].str.contains('Fruit') |
                                          df_filtered_comp['food_category'].str.contains('Vegetable') |
                                          df_filtered_comp['food_category'].str.contains('Grain')].copy()

    df_filtered_common['category_group'] = df_filtered_common.apply(group_category, axis=1)

    #dropping duplicates
    veg_clean = df_filtered_common.drop_duplicates('food_name')

    #removing impossible values for 100 g of food
    veg_clean = veg_clean[~(veg_clean["calories"] > 900)]
    veg_clean = veg_clean[~(veg_clean["carbs_g"] > 100)]
    veg_clean = veg_clean[~(veg_clean["fat_g"] > 100)]
    veg_clean = veg_clean[~(veg_clean["fiber_g"] > 100)]

    #marking juices, drinks, oils, and jams so they can be filtered out
    veg_clean = veg_clean.copy()
    veg_clean['whole_foods'] = ~veg_clean['food_category'].str.lower().str.contains('nectar|drink|oil|jam|jelly')
    return veg_clean

#loading data
veg_clean = load_and_clean('data/comprehensive_foods_usda.csv')

# sidebar filters
st.sidebar.header("Filters")
groups = st.sidebar.multiselect("Food group", ["Fruit", "Veggie", "Grain"],
                                default=["Veggie"])
whole_only = st.sidebar.checkbox("Whole foods only (no juices, drinks, oils, jams)")
search = st.sidebar.text_input("search food name")

df = veg_clean[veg_clean['category_group'].isin(groups)]
if whole_only:
    df = df[df['whole_foods']]
if search:
    df = df[df['food_name'].str.contains(search, case=False, na=False)]

# pages
st.title("Fruit, Veggie & Grain Explorer")
st.caption("USDA data; nutrients per 100 g. Missing values are left blank.")

if df.empty:
    st.warning("No foods match these filters.")
    st.stop()

c1, c2, c3, c4 = st.columns(4)
c1.metric("Foods", f"{len(df):,}")
c2.metric("Median calories", f"{df['calories'].median():.0f}")
c3.metric("Median protein (g)", f"{df['protein_g'].median():.1f}")
c4.metric("Median fiber (g)", f"{df['fiber_g'].median():.1f}")

tab_charts, tab_summary, tab_data = st.tabs(["Charts", "Summary", "Data"])

# charts
with tab_charts:
    options = numeric_vals + ["health_score"]
    nutrient = st.selectbox("Nutrient", options, index=1)

    left, right = st.columns(2)

    with left:
        #bar plot
        fig, ax = plt.subplots()
        sns.barplot(data=df, 
                    x="category_group", 
                    y=nutrient, 
                    hue="category_group",
                    estimator="median", 
                    errorbar=None, 
                    ax=ax)
        ax.set_title(f"Median {nutrient} by Category Group")
        st.pyplot(fig)
        plt.close(fig)

    with right:
        #box plot
        fig, ax = plt.subplots()
        sns.boxplot(data=df, 
                    x="category_group", 
                    y=nutrient, 
                    hue="category_group", 
                    ax=ax)
        ax.set_title(f"{nutrient} by Category Group")
        st.pyplot(fig)
        plt.close(fig)

    left, right = st.columns(2)

    with left:
        #scatter plot of two nutrients
        x_col = st.selectbox("Scatter x-axis", 
                             options, 
                             index=options.index("sugar_g"))
        y_col = st.selectbox("Scatter y-axis", 
                             options, 
                             index=options.index("fiber_g"))
        fig, ax = plt.subplots()
        sns.scatterplot(data=df, 
                        x=x_col, 
                        y=y_col, 
                        hue="category_group", 
                        alpha=0.5, 
                        ax=ax)
        ax.set_title(f"{y_col} vs {x_col}")
        st.pyplot(fig)
        plt.close(fig)

    with right:
        #distribution plot
        st.write("")
        st.write("")
        st.write("")
        st.write("")
        fig, ax = plt.subplots()
        sns.kdeplot(data=df, x=nutrient, hue="category_group", multiple="stack",
                    warn_singular=False, ax=ax)
        ax.set_title(f"{nutrient} Distribution by Category Group")
        st.pyplot(fig)
        plt.close(fig)

# summaries
with tab_summary:
    st.subheader("Median values by group")
    st.dataframe(df.groupby("category_group")[options].median().round(3))
    st.subheader("Overall summary")
    st.dataframe(df[["calories", "protein_g", "carbs_g", "fat_g", "fiber_g", "health_score"]].describe().round(3))
    st.subheader("Missing values")
    st.dataframe(df[numeric_vals].isna().sum().rename("missing"))

# data
with tab_data:
    show = ["food_name", "category_group", "food_category", "data_type"] + options
    st.dataframe(df[show], hide_index=True)
    st.download_button("Download filtered data (CSV)", df[show].to_csv(index=False).encode(),
                       "filtered_foods.csv", "text/csv")