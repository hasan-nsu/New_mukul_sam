from datetime import date, timedelta

import pandas as pd
import streamlit as st

from core import services as sv, ui
from core.ui import t, money


def _period():
    opts = [t("আজ", "Today"), t("গত ৭ দিন", "Last 7 days"), t("এই মাস", "This month"),
            t("গত মাস", "Last month"), t("নিজে বাছুন", "Custom")]
    p = st.pills(t("সময়", "Period"), opts, default=opts[2], key="db_period") or opts[2]
    today = sv.now().date()
    if p == opts[0]:
        a, b = today, today
    elif p == opts[1]:
        a, b = today - timedelta(days=6), today
    elif p == opts[2]:
        a, b = today.replace(day=1), today
    elif p == opts[3]:
        last_end = today.replace(day=1) - timedelta(days=1)
        a, b = last_end.replace(day=1), last_end
    else:
        r = st.date_input(t("তারিখ থেকে – পর্যন্ত", "From – to"), value=(today.replace(day=1), today), key="db_range")
        a, b = (r if isinstance(r, tuple) and len(r) == 2 else (today, today))
    return a.isoformat(), b.isoformat()


def page():
    c = ui.ctx()
    st.markdown("## " + t("📊 ড্যাশবোর্ড", "📊 Dashboard"))
    ui.flash_show()
    shop = c.shop
    start, end = _period()
    r = sv.period_report(c, shop, start, end)

    m = st.columns(5)
    m[0].metric(t("বিক্রি", "Sales"), money(r["sales"]))
    m[1].metric(t("লাভ (খরচের আগে)", "Gross profit"), money(r["profit"]))
    m[2].metric(t("খরচ", "Expenses"), money(r["expenses"]))
    m[3].metric(t("নিট লাভ", "Net profit"), money(r["profit"] - r["expenses"]))
    m[4].metric(t("পণ্য বিক্রি", "Items sold"), ui.qty(r["items"]))
    st.caption(t("লাভ = বিক্রির দাম − শেষ কেনা দাম। শুধু জানার জন্য।", "Profit = selling price − latest buying price. Information only."))

    daily = pd.DataFrame({t("বিক্রি", "Sales"): r["daily"]}).fillna(0)
    if len(daily) > 1:
        st.subheader(t("দৈনিক বিক্রি", "Daily sales"))
        st.bar_chart(daily, height=280, color="#0E4D4A")

    a, b = st.columns(2, gap="large")
    with a:
        st.subheader(t("⭐ বেশি বিক্রি হওয়া পণ্য", "⭐ Best-selling products"))
        tp = r["top_products"]
        if len(tp):
            tp = tp.sort_values("qty", ascending=False).head(10)
            st.dataframe({t("পণ্য", "Product"): tp.index.tolist(), t("কতটি", "Qty"): [ui.qty(x) for x in tp["qty"]],
                          t("টাকা", "Amount"): [money(x) for x in tp["amount"]]}, hide_index=True, width="stretch")
        else:
            st.caption(t("এই সময়ে কোনো বিক্রি নেই।", "No sales in this period."))
        if r["open_issues"] > 0.5:
            st.markdown(f"<div class='nm-quiet'>🔴 {t('এখনো বাকি (সব দিনের)', 'Still unpaid (all days)')}: "
                        f"<b>{money(r['open_issues'])}</b></div>", unsafe_allow_html=True)
    with b:
        st.subheader(t("স্টক কম", "Low stock"))
        tb = sv.stock_table(c, shop)
        low = tb[tb["stock"] <= tb["min_stock"]] if len(tb) else tb
        if len(low):
            st.dataframe({t("পণ্য", "Product"): low["name"].tolist(), t("স্টক", "Stock"): [ui.qty(x) for x in low["stock"]]},
                         hide_index=True, width="stretch")
        else:
            st.caption(t("সব পণ্যের স্টক ঠিক আছে।", "All products have enough stock."))
        st.subheader(t("🐢 ৬০ দিনে বিক্রি হয়নি", "🐢 Not sold in 60 days"))
        sl = sv.slow_movers(c, shop)
        if len(sl):
            st.dataframe({t("পণ্য", "Product"): sl["name"].tolist(), t("স্টক", "Stock"): [ui.qty(x) for x in sl["stock"]]},
                         hide_index=True, width="stretch")
        else:
            st.caption("—")

    st.subheader(t("🌙 দিন শেষের হিসাব", "🌙 Day closings"))
    cl = c.read("closings", shop)
    cl = cl[(cl["date"] >= start) & (cl["date"] <= end)] if len(cl) else cl
    crow = [{t("তারিখ", "Date"): ui.date_label(x["date"]), t("কে", "By"): x["staff"],
             t("থাকার কথা", "Expected"): money(x["expected"]), t("গুনে পাওয়া", "Counted"): money(x["counted"]),
             t("পার্থক্য", "Difference"): ("🔴 " if x["difference"] < -0.5 else "") + money(x["difference"])}
            for _, x in (cl.sort_values("created_at", ascending=False).iterrows() if len(cl) else [])]
    if crow:
        st.dataframe(pd.DataFrame(crow), hide_index=True, width="stretch")
    else:
        st.caption("—")

    if c.store.kind == "gsheet":
        if st.button(t("🔄 Google Sheet-এর ⭐ সারাংশ ট্যাব আপডেট করুন", "🔄 Update the ⭐ summary tabs in Google Sheets")):
            try:
                sv.refresh_summaries(c, shop)
                st.success(t("✅ আপডেট হয়েছে", "✅ Updated"))
            except Exception:
                ui.save_failed_msg()
