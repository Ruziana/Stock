import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime, timezone
from urllib.parse import quote

import math

def ceil_cent(amount):
    """Round a USD fee up to the nearest cent."""
    return math.ceil(max(0.0, float(amount)) * 100 - 1e-9) / 100

st.set_page_config(page_title="NASDAQ Trading Toolkit", page_icon="📈", layout="wide")
st.title("📊 NASDAQ Trading Toolkit")
page = st.sidebar.radio("Menu aplikasi", ["Scanner NASDAQ", "Kalkulator Sahaja"], index=0)
if page == "Scanner NASDAQ":
    st.header("📈 Pengimbas NASDAQ: Carta, Volume & Berita (30 Minit)")
    st.caption("Momentum intrahari • VWAP/EMA • Volume relatif • Corak candle • Anggaran tekanan belian • Berita • Jangkaan 30 minit")
    st.warning("Alat bantuan analisis sahaja. Jangkaan 30 minit ialah kebarangkalian, bukan ramalan terjamin. Data Yahoo Finance mungkin lewat atau tidak lengkap. Sahkan harga dan pesanan melalui broker.")

DEFAULTS = ["NVDA","AMD","TSLA","AAPL","MSFT","META","AMZN","PLTR","COIN","MSTR","QQQ","MU","AVGO","GOOGL","NFLX","SMCI","HOOD","ARM","PANW","CRWD"]

NASDAQ100_UNIVERSE = [
    "AAPL","ABNB","ADBE","ADI","ADP","ADSK","AEP","AMAT","AMD","AMGN","AMZN","ANSS","APP",
    "ARM","ASML","AVGO","AZN","BIIB","BKNG","BKR","CCEP","CDNS","CDW","CEG","CHTR","CMCSA",
    "COST","CPRT","CRWD","CSCO","CSX","CTAS","CTSH","DASH","DDOG","DXCM","EA","EXC","FANG",
    "FAST","FTNT","GEHC","GILD","GOOG","GOOGL","HON","IDXX","ILMN","INTC","INTU","ISRG",
    "KDP","KHC","KLAC","LIN","LRCX","LULU","MAR","MCHP","MDLZ","MELI","META","MNST","MRNA",
    "MRVL","MSFT","MSTR","MU","NFLX","NVDA","NXPI","ODFL","ON","ORLY","PANW","PAYX","PCAR",
    "PDD","PEP","PLTR","QCOM","REGN","ROP","ROST","SBUX","SIRI","SMCI","SNPS","TEAM","TMUS",
    "TSLA","TTD","TTWO","TXN","VRSK","VRTX","WBD","WDAY","XEL","ZS"
]

if page == 'Scanner NASDAQ':
    with st.sidebar:
        st.header("Tetapan pengimbas")
        mode = st.radio("Mod imbasan", ["Senarai saham pilihan", "Imbas NASDAQ-100 automatik"])

        # Filter always visible in sidebar, placed directly under mode selection.
        scan_count = st.selectbox(
            "🔢 Bilangan saham untuk imbasan",
            options=["10", "20", "30", "40", "Semua"],
            index=1,
            key="sidebar_scan_count"
        )

        if mode == "Senarai saham pilihan":
            tickers_text = st.text_area("Simbol saham (pisahkan dengan koma)", ",".join(DEFAULTS), height=120)
            custom_tickers = list(dict.fromkeys(t.strip().upper() for t in tickers_text.split(",") if t.strip()))
            tickers = custom_tickers[:len(custom_tickers)] if scan_count == "Semua" else custom_tickers[:int(scan_count)]
            st.caption(f"Senarai pilihan: imbas {len(tickers)} simbol yang dimasukkan.")
        else:
            tickers = NASDAQ100_UNIVERSE if scan_count == "Semua" else NASDAQ100_UNIVERSE[:int(scan_count)]
            st.caption(f"Imbas {len(tickers)} saham daripada senarai NASDAQ-100 terbina. 'Semua' = seluruh senarai terbina, bukan semua saham NASDAQ.")
        interval = st.selectbox("Tempoh carta", ["1m","2m","5m","15m"], index=2)
        period = st.selectbox("Tempoh data intrahari", ["1d","5d","7d"], index=1)
        bars_ahead = st.slider("Tempoh jangkaan (minit)", 15, 60, 30, 5)
        min_score = st.slider("Skor bullish minimum untuk label BELI", 50, 85, 65, 1)
        run = st.button("🔎 Imbas sekarang", type="primary", use_container_width=True)
        st.caption("Data 1 minit biasanya mempunyai sejarah pendek. Gunakan 5 atau 15 minit untuk signal lebih stabil.")

    if not tickers:
        st.info("Tiada saham dipilih.")
        st.stop()

    @st.cache_data(ttl=120, show_spinner=False)
    def fetch_intraday(ticker, period, interval):
        try:
            df = yf.download(ticker, period=period, interval=interval, auto_adjust=True, progress=False, prepost=False)
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.get_level_values(0)
            df = df.rename(columns=str.title)
            needed = ["Open","High","Low","Close","Volume"]
            if not all(c in df.columns for c in needed):
                return pd.DataFrame()
            df = df[needed].dropna()
            return df
        except Exception:
            return pd.DataFrame()

    @st.cache_data(ttl=600, show_spinner=False)
    def fetch_news(ticker):
        try:
            news = yf.Ticker(ticker).news or []
            out=[]
            for item in news[:8]:
                content=item.get("content", item)
                title=content.get("title") or item.get("title") or ""
                publisher=content.get("provider",{}).get("displayName") or item.get("publisher") or ""
                link=content.get("canonicalUrl",{}).get("url") or item.get("link") or ""
                if title:
                    out.append({"Headline":title,"Publisher":publisher,"Link":link})
            return out
        except Exception:
            return []

    def analyze(ticker, df, horizon, buy_threshold):
        if df.empty or len(df) < 25:
            return None
        d=df.copy()
        c=d["Close"]; h=d["High"]; l=d["Low"]; o=d["Open"]; v=d["Volume"]
        d["EMA9"]=c.ewm(span=9,adjust=False).mean()
        d["EMA20"]=c.ewm(span=20,adjust=False).mean()
        typical=(h+l+c)/3
        d["VWAP"]=((typical*v).cumsum()/v.replace(0,np.nan).cumsum()).fillna(method="ffill")
        d["VolAvg20"]=v.rolling(20).mean()
        d["RVOL"]=v/(d["VolAvg20"].replace(0,np.nan))
        d["Range"]=h-l
        d["ATR"]=d["Range"].rolling(14).mean()
        last=d.iloc[-1]; prev=d.iloc[-2]
        price=float(last["Close"])
        score=50
        factors=[]
        # Trend / EMA structure
        if last["Close"]>last["EMA9"]>last["EMA20"]: score+=15; factors.append("Harga > EMA9 > EMA20 (bullish trend)")
        elif last["Close"]<last["EMA9"]<last["EMA20"]: score-=15; factors.append("Harga < EMA9 < EMA20 (bearish trend)")
        else: factors.append("EMA9/EMA20 bercampur (trend belum jelas)")
        # VWAP bias
        if price>last["VWAP"]: score+=10; factors.append("Harga di atas VWAP")
        else: score-=10; factors.append("Harga di bawah VWAP")
        # Short momentum
        ret=float(c.pct_change(5).iloc[-1]*100)
        if ret>0.25: score+=10; factors.append(f"Momentum 5 bar positif ({ret:.2f}%)")
        elif ret<-0.25: score-=10; factors.append(f"Momentum 5 bar negatif ({ret:.2f}%)")
        # Relative volume
        rvol=float(last["RVOL"]) if pd.notna(last["RVOL"]) else 1.0
        if rvol>=1.5 and price>last["EMA9"]: score+=10; factors.append(f"Relative volume tinggi ({rvol:.2f}x), harga menguat")
        elif rvol>=1.5 and price<last["EMA9"]: score-=8; factors.append(f"Relative volume tinggi ({rvol:.2f}x), harga melemah")
        else: factors.append(f"Relative volume {rvol:.2f}x (belum luar biasa)")
        # Candle body/wick and simple pattern
        body=abs(float(last["Close"]-last["Open"]))
        candle_range=max(float(last["High"]-last["Low"]),1e-8)
        if last["Close"]>last["Open"] and body/candle_range>0.55: score+=5; factors.append("Candle bullish dengan body jelas")
        elif last["Close"]<last["Open"] and body/candle_range>0.55: score-=5; factors.append("Candle bearish dengan body jelas")
        if prev["Close"]<prev["Open"] and last["Close"]>last["Open"] and last["Close"]>prev["Open"] and last["Open"]<prev["Close"]:
            score+=6; factors.append("Bullish engulfing (perlu candle confirmation)")
        # Buying pressure proxy, not true bid/ask order flow
        signed_vol=np.where(c>o, v, np.where(c<o,-v,0))
        recent=signed_vol[-10:].sum()
        total=v[-10:].sum()
        pressure=float(recent/total) if total else 0
        if pressure>0.2: score+=7; factors.append("Proxy tekanan belian positif (volume candle naik lebih dominan)")
        elif pressure<-0.2: score-=7; factors.append("Proxy tekanan jualan dominan")
        else: factors.append("Tekanan belian/jualan bercampur")
        score=int(np.clip(score,0,100))
        label="BELI" if score>=buy_threshold and price>last["EMA9"] else ("ELAK" if score<40 or price<last["VWAP"] and price<last["EMA20"] else "TUNGGU")
        # ATR-based illustrative expected range, scaled to forecast horizon
        atr=float(last["ATR"]) if pd.notna(last["ATR"]) and last["ATR"]>0 else price*0.003
        bars=int(max(1,horizon/(1 if interval=="1m" else 2 if interval=="2m" else 5 if interval=="5m" else 15)))
        scale=np.sqrt(min(bars,30))
        drift=(score-50)/50 * atr * 0.35 * scale
        band=atr*0.65*scale
        low_fore=price+drift-band; high_fore=price+drift+band
        return {"Ticker":ticker,"Signal":label,"Bullish score":score,"Last price":price,"VWAP":float(last["VWAP"]),"EMA9":float(last["EMA9"]),"EMA20":float(last["EMA20"]),"RVOL":rvol,"5-bar momentum %":ret,"Buy-pressure proxy":pressure,"Expected range (illustrative)":f"{low_fore:.2f} – {high_fore:.2f}","Factors":factors,"Data time":str(d.index[-1])}

    if run or "results" not in st.session_state:
        results=[]; news_by_ticker={}
        progress=st.progress(0)
        for i,t in enumerate(tickers):
            data=fetch_intraday(t,period,interval)
            res=analyze(t,data,bars_ahead,min_score)
            if res: results.append(res)
            news_by_ticker[t]=fetch_news(t)
            progress.progress((i+1)/len(tickers))
        st.session_state.results=results
        st.session_state.news=news_by_ticker
        st.session_state.scanned_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    results=st.session_state.results
    if not results:
        st.error("Tiada data intrahari diterima. Cuba tempoh carta lain atau kurangkan bilangan saham.")
        st.stop()

    dfout=pd.DataFrame(results).sort_values("Bullish score",ascending=False)
    st.caption(f"Imbasan terakhir: {st.session_state.get('scanned_at','')} • Masa data setiap saham mungkin lewat.")
    c1,c2,c3=st.columns(3)
    c1.metric("Saham diimbas",len(dfout))
    c2.metric("Cadangan BELI",int((dfout["Signal"]=="BELI").sum()))
    c3.metric("TUNGGU / ELAK",int((dfout["Signal"]!="BELI").sum()))
    st.subheader(f"Jangkaan pergerakan (boleh ubah: {bars_ahead} min)")
    st.markdown("**Warna cadangan:** 🟩 BELI &nbsp;&nbsp; 🩶 TUNGGU &nbsp;&nbsp; 🟥 ELAK")
    st.dataframe(dfout[["Ticker","Signal","Bullish score","Last price","VWAP","EMA9","EMA20","RVOL","5-bar momentum %","Buy-pressure proxy","Expected range (illustrative)","Data time"]].rename(columns={"Ticker":"Saham","Signal":"Cadangan","Bullish score":"Skor bullish","Last price":"Harga terakhir","5-bar momentum %":"Momentum 5 bar (%)","Buy-pressure proxy":"Anggaran tekanan belian","Expected range (illustrative)":"Julat jangkaan (anggaran)","Data time":"Masa data"}).style.map(lambda x: "background-color: #d9f2df; color: #14532d; font-weight: bold" if x=="BELI" else ("background-color: #e5e7eb; color: #374151; font-weight: bold" if x=="TUNGGU" else ("background-color: #fee2e2; color: #991b1b; font-weight: bold" if x=="ELAK" else "")), subset=["Cadangan"]),use_container_width=True,hide_index=True)
    st.download_button("Muat turun keputusan imbasan (CSV)",dfout.to_csv(index=False).encode("utf-8"),"nasdaq_scan.csv","text/csv")

    st.subheader("Chart review & news")
    selected=st.selectbox("Pilih saham",dfout["Ticker"].tolist())
    row=next(x for x in results if x["Ticker"]==selected)
    signal_color={"BELI":"#15803d","TUNGGU":"#6b7280","ELAK":"#dc2626"}.get(row["Signal"],"#374151")
    st.markdown(f"<span style='background-color:{signal_color};color:white;padding:6px 12px;border-radius:8px;font-weight:bold'>CADANGAN: {row['Signal']}</span> &nbsp; **Skor bullish: {row['Bullish score']}/100**", unsafe_allow_html=True)
    st.markdown(f"[Open {selected} chart in TradingView](https://www.tradingview.com/chart/?symbol={quote(selected)} )")
    st.write("**Faktor analisis carta**")
    for f in row["Factors"]: st.write("• "+f)
    st.write("**Berita terkini (jika tersedia)**")
    items=st.session_state.news.get(selected,[])
    if items:
        for n in items:
            if n["Link"]: st.markdown(f"- [{n['Headline']}]({n['Link']}) — {n['Publisher']}")
            else: st.write("- "+n["Headline"])
    else:
        st.info("Tiada berita dipaparkan untuk saham ini. Semak berita kewangan secara manual.")


    st.divider()
st.header("💰 Kalkulator Modal Saham & Sasaran Untung Bersih 3%")
st.caption("Masukkan jumlah aset dan harga saham. Kalkulator menggunakan peruntukan modal yang dipilih untuk membeli saham, kemudian mengira harga dan nilai jual yang diperlukan supaya untung bersih mencapai sasaran daripada nilai saham yang dibeli selepas anggaran fee beli dan jual.")

with st.expander("Kalkulator: modal, break-even dan sasaran untung bersih", expanded=True):
    c1, c2, c3 = st.columns(3)
    with c1:
        asset_value_rm = st.number_input("Jumlah aset / modal tersedia (RM)", min_value=10.0, value=1000.0, step=100.0, key="calc_asset_rm")
        allocation_pct = st.number_input("Peruntukan modal untuk saham (%)", min_value=1.0, max_value=100.0, value=3.0, step=1.0, key="calc_alloc_pct")
    with c2:
        stock_price_usd = st.number_input("Harga beli saham seunit (USD)", min_value=0.01, value=10.00, step=0.10, format="%.4f", key="calc_buy_price")
        calc_fx = st.number_input("Kadar USD → RM", min_value=0.01, value=4.40, step=0.01, format="%.4f", key="calc_fx_rate")
    with c3:
        target_net_pct = st.number_input("Sasaran UNTUNG BERSIH atas nilai saham (%)", min_value=0.1, value=3.0, step=0.5, key="calc_net_target_pct")
        commission_free = st.checkbox("Komisen 0% (jika promosi masih aktif)", value=False, key="calc_commission_free")

    budget_rm = asset_value_rm * allocation_pct / 100.0
    budget_usd = budget_rm / calc_fx
    qty = int(budget_usd / stock_price_usd) if stock_price_usd > 0 else 0
    buy_value_usd = qty * stock_price_usd

    def calc_commission(amount):
        return 0.0 if commission_free or amount <= 0 else ceil_cent(amount * 0.0003)

    def buy_fee(amount, n):
        if n <= 0:
            return 0.0
        return calc_commission(amount) + 0.99 + n * 0.003 + amount * 0.001

    def sell_fee(amount, n):
        if n <= 0:
            return 0.0
        return calc_commission(amount) + 0.99 + n * 0.003 + max(0.01, amount * 0.0000206) + max(0.01, n * 0.000195) + amount * 0.001

    fee_buy_usd = buy_fee(buy_value_usd, qty)
    stock_value_rm = buy_value_usd * calc_fx
    total_buy_cost_rm = (buy_value_usd + fee_buy_usd) * calc_fx
    target_profit_rm = stock_value_rm * target_net_pct / 100.0
    target_profit_usd = target_profit_rm / calc_fx

    def net_profit_at_sale(sale_usd):
        return sale_usd - sell_fee(sale_usd, qty) - buy_value_usd - fee_buy_usd

    def solve_sale_usd(target_profit_usd):
        low = buy_value_usd
        high = max(buy_value_usd * 2.0 + 25.0, buy_value_usd + target_profit_usd + 10.0)
        for _ in range(100):
            mid = (low + high) / 2.0
            if net_profit_at_sale(mid) < target_profit_usd:
                low = mid
            else:
                high = mid
        return high

    required_sale_usd = solve_sale_usd(target_profit_usd) if qty else 0.0
    breakeven_sale_usd = solve_sale_usd(0.0) if qty else 0.0
    sell_fee_target_usd = sell_fee(required_sale_usd, qty) if qty else 0.0
    calculated_net_profit_rm = net_profit_at_sale(required_sale_usd) * calc_fx
    total_fees_rm = (fee_buy_usd + sell_fee_target_usd) * calc_fx

    if qty < 1:
        st.warning(f"Peruntukan modal RM {budget_rm:,.2f} (≈ USD {budget_usd:,.2f}) tidak cukup untuk membeli 1 saham pada harga USD {stock_price_usd:.2f}.")
    else:
        a, b, c, d = st.columns(4)
        a.metric("Modal diperuntukkan", f"RM {budget_rm:,.2f}")
        b.metric("Bilangan saham", f"{qty:,} unit")
        c.metric("Nilai saham dibeli", f"RM {stock_value_rm:,.2f}")
        d.metric(f"Target untung bersih {target_net_pct:.1f}%", f"RM {calculated_net_profit_rm:,.2f}")

        st.subheader("Nilai jual saham yang diperlukan")
        st.write(f"**Harga jual sasaran seunit:** USD {required_sale_usd / qty:,.4f}")
        st.write(f"**Jumlah nilai jual semua saham:** USD {required_sale_usd:,.2f} (≈ RM {required_sale_usd * calc_fx:,.2f})")
        st.write(f"**Harga jual break-even seunit:** USD {breakeven_sale_usd / qty:,.4f}")
        st.write(f"**Nilai jual break-even semua saham:** USD {breakeven_sale_usd:,.2f} (≈ RM {breakeven_sale_usd * calc_fx:,.2f})")
        st.write(f"**Jumlah kos beli termasuk fee:** RM {total_buy_cost_rm:,.2f}")
        st.write(f"**Anggaran jumlah fee beli + jual pada sasaran:** RM {total_fees_rm:,.2f}")
        st.write(f"**Sasaran untung bersih ({target_net_pct:.1f}% nilai saham):** RM {target_profit_rm:,.2f}")
        st.caption("Fee ialah anggaran: komisen 0.03% (atau promosi 0%), platform USD0.99/order, settlement USD0.003/share, SEC/TAF jual dan stamp duty anggaran. Semak contract note; FX, slippage dan caj sebenar boleh berubah.")
st.divider()
st.header("🧮 Kalkulator Untung/Rugi Moomoo Malaysia (Saham AS)")
st.caption("Anggaran kos beli dan jual menggunakan struktur yuran standard Moomoo MY untuk saham AS. Promosi komisen, kadar FX, stamp duty dan caj sebenar boleh berbeza; semak contract note/order details.")

with st.expander("Buka kalkulator Moomoo", expanded=True):
    c1, c2, c3 = st.columns(3)
    with c1:
        shares = st.number_input("Bilangan saham", min_value=1, value=1, step=1)
        buy_price = st.number_input("Harga beli seunit (USD)", min_value=0.0001, value=10.00, step=0.01, format="%.4f")
        sell_price = st.number_input("Harga jual seunit (USD)", min_value=0.0001, value=10.10, step=0.01, format="%.4f")
    with c2:
        fx_rate = st.number_input("Kadar USD → RM", min_value=0.0001, value=4.40, step=0.01, format="%.4f")
        commission_promo = st.checkbox("Promosi komisen 0% (jika akaun layak)", value=False)
        stamp_duty_rate = st.number_input("Anggaran stamp duty (%)", min_value=0.0, value=0.10, step=0.01, format="%.3f")
    with c3:
        extra_fx_rm = st.number_input("Kos FX / kos tambahan (RM)", min_value=0.0, value=0.0, step=0.10, format="%.2f")
        target_profit_rm = st.number_input("Sasaran untung bersih (RM)", min_value=0.0, value=5.0, step=1.0)
        show_fee_detail = st.checkbox("Papar pecahan yuran", value=True)

    def ceil_cent(amount):
        import math
        return math.ceil(max(0.0, amount) * 100 - 1e-9) / 100

    buy_value = shares * buy_price
    sell_value = shares * sell_price

    # Standard Moomoo MY US stock estimate: 0.03% commission (rounded up to cents),
    # USD 0.99 platform fee/order, USD 0.003/share settlement, sell-side SEC and TAF minimums.
    buy_commission = 0.0 if commission_promo else ceil_cent(buy_value * 0.0003)
    sell_commission = 0.0 if commission_promo else ceil_cent(sell_value * 0.0003)
    platform_buy = 0.99
    platform_sell = 0.99
    settlement_buy = shares * 0.003
    settlement_sell = shares * 0.003
    sec_fee = max(0.01, sell_value * 0.0000206)
    taf_fee = max(0.01, shares * 0.000195)
    stamp_buy = buy_value * stamp_duty_rate / 100
    stamp_sell = sell_value * stamp_duty_rate / 100

    buy_fees_usd = buy_commission + platform_buy + settlement_buy + stamp_buy
    sell_fees_usd = sell_commission + platform_sell + settlement_sell + sec_fee + taf_fee + stamp_sell
    gross_usd = sell_value - buy_value
    net_usd = gross_usd - buy_fees_usd - sell_fees_usd
    net_rm = net_usd * fx_rate - extra_fx_rm
    buy_total_rm = (buy_value + buy_fees_usd) * fx_rate
    sell_proceeds_rm = (sell_value - sell_fees_usd) * fx_rate - extra_fx_rm
    cost_pct = (net_rm / buy_total_rm * 100) if buy_total_rm else 0

    st.markdown("### Keputusan anggaran")
    m1, m2, m3 = st.columns(3)
    m1.metric("Untung / rugi bersih (RM)", f"RM {net_rm:,.2f}", delta=f"{cost_pct:.2f}% atas kos beli")
    m2.metric("Jumlah kos beli (RM)", f"RM {buy_total_rm:,.2f}")
    m3.metric("Hasil jual bersih (RM)", f"RM {sell_proceeds_rm:,.2f}")

    if net_rm > 0:
        st.success(f"Untung bersih anggaran: RM {net_rm:,.2f}")
    elif net_rm < 0:
        st.error(f"Rugi bersih anggaran: RM {abs(net_rm):,.2f}")
    else:
        st.info("Anggaran pulang modal.")

    # Search for a sell price that meets target after estimated fees.
    target_usd = (target_profit_rm + extra_fx_rm) / fx_rate if fx_rate else 0
    low, high = buy_price, max(buy_price * 10, buy_price + 100)
    for _ in range(60):
        mid = (low + high) / 2
        sv = shares * mid
        sc = 0.0 if commission_promo else ceil_cent(sv * 0.0003)
        stamp_s = sv * stamp_duty_rate / 100
        sf = sc + platform_sell + settlement_sell + max(0.01, sv * 0.0000206) + max(0.01, shares * 0.000195) + stamp_s
        net_target = ((sv - sf) - (buy_value + buy_fees_usd)) * fx_rate - extra_fx_rm
        if net_target < target_profit_rm:
            low = mid
        else:
            high = mid
    target_sell_price = high
    st.write(f"**Harga jual anggaran untuk capai sasaran RM {target_profit_rm:,.2f}:** USD {target_sell_price:.4f} seunit.")
    st.write(f"**Harga jual pulang modal anggaran:** USD {max(0, buy_price + (buy_fees_usd + sell_fees_usd) / shares):.4f} seunit.")
    if show_fee_detail:
        fee_table = pd.DataFrame([
            ["Komisen beli", buy_commission], ["Platform fee beli", platform_buy],
            ["Settlement beli", settlement_buy], ["Stamp duty beli (anggaran)", stamp_buy],
            ["Komisen jual", sell_commission], ["Platform fee jual", platform_sell],
            ["Settlement jual", settlement_sell], ["SEC fee (jual)", sec_fee],
            ["TAF (jual)", taf_fee], ["Stamp duty jual (anggaran)", stamp_sell],
        ], columns=["Komponen yuran", "USD"])
        st.dataframe(fee_table, use_container_width=True, hide_index=True)
        st.write(f"**Jumlah yuran beli:** USD {buy_fees_usd:.4f}  •  **Jumlah yuran jual:** USD {sell_fees_usd:.4f}")
    if shares == 1:
        st.warning("Untuk 1 saham, platform fee USD0.99 setiap order boleh jadi besar berbanding keuntungan kecil. Kiraan ini anggaran sahaja; caj sebenar bergantung pada order, promosi, FX dan contract note.")
    st.caption("Kadar standard yang digunakan: komisen 0.03% (dibundarkan ke sen), platform fee USD0.99/order, settlement USD0.003/share, SEC fee jual, TAF jual dan stamp duty anggaran. Kadar stamp duty di sini boleh diubah; bukan pengesahan caj tepat untuk setiap transaksi.")

st.subheader("Cara membaca keputusan")
st.markdown("""
- **BELI** = bullish score passes your threshold and price is above EMA9. It is a watch signal, not an instruction to buy blindly.
- **TUNGGU** = mixed/unclear conditions; wait for confirmation.
- **ELAK** = weak score or bearish price structure.
- **VWAP** is an intraday reference; price above it can indicate positive intraday bias, below it negative bias.
- **RVOL** compares current bar volume with a rolling average of recent bars. It can be noisy early in a session.
- **Buy-pressure proxy** estimates volume on green candles minus red candles. It is NOT true bid/ask delta, order book depth, or verified customer buying.
- **Expected range** is an ATR/volatility-based scenario band, not a trained price forecast or target. Sudden news, halts, market-wide moves and spreads can invalidate it.
""")
st.caption("Uji signal menggunakan data sejarah, backtesting, kos transaksi dan slippage sebelum menggunakan wang sebenar.")
