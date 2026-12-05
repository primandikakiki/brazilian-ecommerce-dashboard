# Brazilian E-Commerce Public Dataset Dashboard ✨

Proyek analisis data dan *dashboard* interaktif berbasis Streamlit untuk mengeksplorasi **Brazilian E-Commerce Public Dataset**. Analisis ini mencakup performa kategori produk berdasarkan total pendapatan dan jumlah pesanan, dampak keterlambatan pengiriman terhadap skor ulasan pelanggan di 5 wilayah terbesar, distribusi pelanggan antar wilayah, serta segmentasi pelanggan menggunakan metode RFM (*Recency, Frequency, Monetary*).

## Struktur Direktori
```text
submission/
├── dashboard/
│   ├── dashboard.py
│   └── main_data.csv
├── E-Commerce Public Dataset/
├── Proyek_Analisis_Data.ipynb
├── README.md
└── requirements.txt
```

## Setup Environment - Anaconda
```bash
conda create --name e-commerce-public python=3.9
conda activate e-commerce-public
pip install -r requirements.txt
```

## Setup Environment - Shell/Terminal
```bash
mkdir submission
cd submission
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS/Linux
pip install -r requirements.txt
```

## Menjalankan Dashboard Streamlit
Pastikan posisi terminal berada di folder utama (`submission`), lalu jalankan perintah berikut:
```bash
streamlit run dashboard/dashboard.py
```