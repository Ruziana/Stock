# Pengimbas NASDAQ BM + Kalkulator Yuran Moomoo MY

## Ciri baharu
- Imbasan automatik boleh pilih 10, 20, 30, 40 atau 50 saham supaya lebih pantas berbanding imbas 100 saham.
- Kalkulator untung/rugi untuk saham AS dengan anggaran yuran standard Moomoo Malaysia.
- Kiraan komisen, platform fee, settlement, SEC fee, TAF dan stamp duty anggaran.
- Anggaran harga jual untuk capai sasaran untung bersih RM serta harga pulang modal.
- Pilihan promosi komisen 0% jika akaun memang layak; kadar FX dan stamp duty boleh diubah.

## Cara pasang
1. Pasang Python 3.10 atau lebih baharu.
2. Buka terminal dalam folder ini dan jalankan:
   `python -m pip install -r requirements.txt`
3. Jalankan aplikasi:
   `python -m streamlit run app.py`

## Nota penting
- Data intrahari Yahoo Finance boleh lewat, terhad atau tidak lengkap.
- Isyarat BELI/TUNGGU/ELAK dan julat jangkaan ialah alat analisis, bukan nasihat atau jaminan keuntungan.
- Kalkulator menggunakan kadar yuran standard sebagai anggaran. Promosi, kadar FX, stamp duty, penggabungan fill dan caj lain boleh berubah. Contract note/order details Moomoo ialah rujukan akhir.
- Senarai NASDAQ-100 yang terbina adalah statik dan bukan semua saham NASDAQ.


## Kalkulator bajet + sasaran 3%
Masukkan nilai aset/bajet RM, peruntukan untuk satu trade, harga saham USD dan kadar USD/RM. Aplikasi mengira bilangan saham yang muat dalam bajet, sasaran harga selepas kenaikan 3% (atau kadar yang ditetapkan), dan anggaran untung bersih selepas yuran Moomoo MY. Angka fee ialah anggaran, bukan contract note rasmi.

Kalkulator bajet kini turut memaparkan nilai keseluruhan saham yang perlu dijual pada sasaran kenaikan (USD dan RM), serta hasil jual selepas anggaran yuran jual.

Versi terkini: kalkulator mengira allocation saham sebagai 3% daripada keseluruhan nilai aset yang dimasukkan, memaparkan nilai allocation RM/USD dan baki 97% aset. Bilangan saham serta nilai jual pada target gain dikira berdasarkan allocation 3% itu.

Kalkulator dibina semula untuk mengira bilangan saham, harga jual break-even, dan nilai jual diperlukan bagi mencapai untung bersih 3% (atau sasaran lain) daripada nilai saham yang dibeli selepas anggaran fee beli/jual.

Menu sidebar kini memisahkan 'Scanner NASDAQ' dan 'Kalkulator Sahaja'. Dalam mod kalkulator, bahagian scanner dan tetapan imbasan disembunyikan.
