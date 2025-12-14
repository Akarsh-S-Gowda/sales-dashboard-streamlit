# Sales Dashboard (Streamlit)

A comprehensive interactive dashboard built with Python and Streamlit to analyze sales data. This tool allows users to upload raw sales data (CSV or Excel), automatically detects relevant columns, and generates key metrics and visualizations instantly.

## 🚀 Features

* **Universal File Support**: Upload `.csv`, `.xls`, or `.xlsx` files.
* **Smart Auto-Detection**: The app attempts to automatically identify your Date, Sales, Product, and Region columns.
* **Data Cleaning**: Options to filter out rows with missing dates or sales figures.
* **Interactive Visualizations**:
    * **Time Series**: Trends over Days, Weeks, or Months (using Plotly).
    * **Top Products**: Bar chart of best-selling items.
    * **Heatmap**: Region vs. Product sales performance.
    * **Distribution**: Histogram of order values.
* **Aggregations & Export**: Group data by Product, Region, or Date and download the results as a CSV.

## 🛠️ Installation

1.  **Clone the repository** (or download the files):
    ```bash
    git clone [https://github.com/YOUR_USERNAME/sales-dashboard-streamlit.git](https://github.com/YOUR_USERNAME/sales-dashboard-streamlit.git)
    cd sales-dashboard-streamlit
    ```

2.  **Create a virtual environment** (optional but recommended):
    * Windows: `python -m venv venv` then `.\venv\Scripts\activate`
    * Mac/Linux: `python3 -m venv venv` then `source venv/bin/activate`

3.  **Install dependencies**:
    ```bash
    pip install -r requirements.txt
    ```

##  ▶️ Usage

1.  Run the application:
    ```bash
    streamlit run app.py
    ```
2.  The dashboard will open in your browser (usually `http://localhost:8501`).
3.  Upload your dataset via the sidebar.
4.  **Note on Dataset**: Ideally, your file should contain a **Date** column, a numeric **Sales/Revenue** column, a **Product** column, and a **Region** column.

## 📂 Project Structure

* `app.py`: Main application code containing UI layout and logic.
* [cite_start]`requirements.txt`: List of Python dependencies (Streamlit, Pandas, Plotly, OpenPyXL)[cite: 1].