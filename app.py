import streamlit as st
from pytrends.request import TrendReq
from wordcloud import WordCloud
import matplotlib.pyplot as plt
from collections import Counter
import re
import random

# ---------------------------
# 1. 국가별 고유 페르소나 엔진 (현지어-한국어 1:1 매칭 템플릿)
# ---------------------------
MARKET_CONFIG = {
    "United States": {
        "geo": "US", "lang": "en",
        "patterns": [
            {"target": "The #1 {attr} solution: {brand} {kw}.", "ko": "미국 시장 1위 {attr} 솔루션: {brand} {kw}."},
            {"target": "Upgrade your routine with {brand}. Powerful {attr} results.", "ko": "{brand}로 일상을 업그레이드하세요. 강력한 {attr} 효과를 선사합니다."},
            {"target": "Tired of weak results? {brand} {kw} delivers {attr}.", "ko": "미비한 효과에 지쳤나요? {brand} {kw}가 확실한 {attr} 결과물을 제공합니다."},
            {"target": "Experience pro-level {attr} with {brand}.", "ko": "{brand}와 함께 프로급 {attr} 케어를 경험해보세요."},
            {"target": "Don't settle for less. {brand} is your {attr} expert.", "ko": "최고를 선택하세요. {brand}는 당신의 {attr} 전문가입니다."}
        ]
    },
    "Japan": {
        "geo": "JP", "lang": "ja",
        "patterns": [
            {"target": "{brand} {kw}で叶える、究極の{attr}ケア。", "ko": "{brand} {kw}로 이루는 궁극의 {attr} 케어."},
            {"target": "話題の{brand}！{kw}を活かした{attr}の新常識。", "ko": "일본 화제의 {brand}! {kw}를 활용한 {attr}의 새로운 상식."},
            {"target": "K-Beautyの神髄、{brand} {kw}で理想の{attr}肌へ。", "ko": "K-뷰티의 정수, {brand} {kw}로 꿈꾸던 {attr} 피부를 완성하세요."},
            {"target": "心地よい{attr}体験を、{brand} {kw}と共に。", "ko": "기분 좋은 {attr} 체험을 {brand} {kw}와 함께 즐겨보세요."},
            {"target": "自分へのご褒美に。{brand} {kw}が生み出す{attr}の輝き。", "ko": "나를 위한 선물로. {brand} {kw}가 만드는 {attr}의 광채."}
        ]
    },
    "Vietnam": {
        "geo": "VN", "lang": "vi",
        "patterns": [
            {"target": "Siêu phẩm {brand} {kw} ✨ Bí quyết cho làn da {attr}!", "ko": "슈퍼 아이템 {brand} {kw} ✨ {attr} 피부를 위한 비결!"},
            {"target": "Hot trend {kw}! {brand} mang đến hiệu quả {attr} cực đỉnh.", "ko": "핫 트렌드 {kw}! {brand}가 {attr} 효과의 정점을 보여줍니다."},
            {"target": "Làn da {attr} rạng rỡ ngay hôm nay cùng {brand} 🔥", "ko": "오늘부터 {brand}와 함께 빛나는 {attr} 피부를 만드세요 🔥"},
            {"target": "Đừng bỏ lỡ {kw}! {brand} giúp bạn sở hữu vẻ đẹp {attr}.", "ko": "{kw}를 놓치지 마세요! {brand}가 {attr}한 아름다움을 찾아줍니다."},
            {"target": "Trải nghiệm sự khác biệt với {brand} {kw}. Làn da {attr} hoàn hảo!", "ko": "{brand} {kw}로 차이를 경험하세요. 완벽한 {attr} 피부!"}
        ]
    },
    "Thailand": {
        "geo": "TH", "lang": "th",
        "patterns": [
            {"target": "ที่สุดของความสวย! {brand} {kw} เพื่อผิว {attr} 💖", "ko": "아름다움의 정점! {attr} 피부를 위한 {brand} {kw} 💖"},
            {"target": "ไอเทม {kw} ที่ทุกคนต้องมี! {brand} ช่วยดูแลผิว {attr}", "ko": "모두의 필수템 {kw}! {brand}가 당신의 {attr} 피부를 케어합니다."},
            {"target": "สัมผัสผิว {attr} สุขภาพดีด้วย {brand} {kw} ✨", "ko": "{brand} {kw}로 건강한 {attr} 피부를 느껴보세요 ✨"},
            {"target": "เทรนด์ใหม่ {kw}! {brand} ตอบโจทย์ทุกความต้องการ {attr}", "ko": "새로운 트렌드 {kw}! {brand}가 {attr}에 대한 모든 니즈를 해결합니다."},
            {"target": "เผยผิว {attr} อย่างมั่นใจ พร้อมรับทุกสถานการณ์กับ {brand} {kw} 🔥", "ko": "{brand} {kw}와 함께 어떤 상황에서도 자신 있는 {attr} 피부를 뽐내세요 🔥"}
        ]
    }
}

# ---------------------------
# 2. 제품 특성별 어휘 엔진 (카테고리 판별용)
# ---------------------------
PRODUCT_CONTEXT = {
    "sun": {
        "keys": ["sun", "spf", "uv", "block", "shield", "outdoor", "sunscreen"],
        "en": "UV protection", "ja": "紫外線対策", "vi": "chống nắng", "th": "ป้องกันแสงแด드", "ko": "강력 자외선 차단"
    },
    "moist": {
        "keys": ["moist", "hydra", "water", "dry", "cream", "dewy", "inner", "barrier", "atobarrier", "lotion"],
        "en": "deep hydration", "ja": "濃密な保湿", "vi": "cấp ẩm sâu", "th": "เติมความชุ่มชื้น", "ko": "깊은 수분 보습"
    },
    "cushion": {
        "keys": ["cushion", "pact", "cover", "foundation", "base", "finish", "makeup"],
        "en": "flawless coverage", "ja": "完璧なカバー力", "vi": "che phủ hoàn hảo", "th": "การปกปิด", "ko": "무결점 밀착 커버"
    },
    "cleansing": {
        "keys": ["clean", "wash", "foam", "oil", "remover", "pore", "balm"],
        "en": "deep cleansing", "ja": "毛穴洗浄", "vi": "làm sạch sâu", "th": "ทำความสะอาดล้ำลึก", "ko": "모공 딥 클렌징"
    },
    "soothing": {
        "keys": ["sooth", "calm", "cica", "sensitive", "relief", "redness", "heartleaf"],
        "en": "skin relief", "ja": "お肌の鎮静", "vi": "làm dị우 da", "th": "ปลอบประโลมผิว", "ko": "민감 피부 진정"
    }
}

# ---------------------------
# 3. 로직 엔진
# ---------------------------

def get_filtered_trends(query, geo):
    pytrends = TrendReq(hl='en-US', tz=360)
    NOISE_BLACKLIST = ["login", "manage", "software", "app", "sign in", "car", "job", "salary"]
    
    try:
        pytrends.build_payload([query], geo=geo, timeframe='today 12-m')
        related = pytrends.related_queries()
        if query in related and related[query]['top'] is not None:
            raw = related[query]['top']['query'].tolist()
            filtered = []
            for w in raw:
                # [중요] 영어 키워드만 남김 (A-Z)
                clean_w = re.sub(r'[^a-zA-Z\s]', '', w).strip()
                if clean_w and not any(noise in clean_w.lower() for noise in NOISE_BLACKLIST):
                    filtered.append(clean_w)
            return filtered
    except Exception as e:
        if "429" in str(e):
            return "BLOCKED" # 차단 발생 시 신호
    return []

def analyze_category(words, query):
    combined = (" ".join(words) + " " + query).lower()
    scores = {cat: 0 for cat in PRODUCT_CONTEXT.keys()}
    
    for cat, data in PRODUCT_CONTEXT.items():
        for key in data["keys"]:
            scores[cat] += combined.count(key)
    
    best_cat = max(scores, key=scores.get)
    return best_cat if scores[best_cat] > 0 else "default"

def generate_localized_ads(brand, keywords, market_name, category):
    config = MARKET_CONFIG[market_name]
    lang = config["lang"]
    patterns = config["patterns"] # 딕셔너리 리스트 (target, ko)
    
    if category != "default":
        attr = PRODUCT_CONTEXT[category].get(lang, PRODUCT_CONTEXT[category]["en"])
        ko_attr = PRODUCT_CONTEXT[category]["ko"]
    else:
        attr = "Premium" if lang == "en" else "K-Beauty"
        ko_attr = "차별화된"

    display_keywords = [k.strip() for k in keywords[:10]]
    if not display_keywords: display_keywords = [brand]

    results = []
    for i in range(5):
        kw = display_keywords[i % len(display_keywords)]
        pattern = patterns[i]
        
        # 현지어 문구 주입
        target_final = pattern["target"].format(brand=brand, kw=kw, attr=attr)
        # 한국어 해석 주입 (국가별 1:1 매칭)
        ko_final = pattern["ko"].format(brand=brand, kw=kw, attr=ko_attr)
        
        results.append({"target": target_final, "ko": ko_final})
    return results

# ---------------------------
# 4. 스트림릿 UI 구성
# ---------------------------
st.set_page_config(page_title="Global Intelligence Board", layout="wide")
st.title("📊 Global Market Intelligence Board")
st.subheader("실시간 데이터 분석 및 전 국가 페르소나 최적화 전략")

with st.sidebar:
    st.header("📍 Market Setting")
    market_choice = st.selectbox("Target Region", list(MARKET_CONFIG.keys()))
    st.write("---")
    st.caption("Clean Data & Fixed Persona v4.0")

brand_input = st.text_input("제품 또는 브랜드명 입력", placeholder="ex) Aestura, Roundlab, Clio")

if st.button("데이터 분석 시작") and brand_input:
    with st.spinner(f"{market_choice} 데이터 분석 중..."):
        config = MARKET_CONFIG[market_choice]
        raw_words = get_filtered_trends(brand_input, config["geo"])
        
        if raw_words == "BLOCKED":
            st.error("🚨 구글 트렌드 API 접근이 일시적으로 차단되었습니다. 약 10분 후 다시 시도하시거나 다른 IP를 사용해 주세요.")
        else:
            all_words = []
            for w in raw_words:
                all_words.extend(w.split())
            
            keyword_counts = Counter(all_words).most_common(20)
            top_keywords = [k for k, c in keyword_counts if len(k) > 1 and k.lower() != brand_input.lower()]

            cat_key = analyze_category(raw_words, brand_input)
            ads = generate_localized_ads(brand_input, top_keywords, market_choice, cat_key)
            
            col1, col2 = st.columns([1, 1])
            with col1:
                st.subheader("📊 Trending Keywords (English Only)")
                if keyword_counts:
                    wc = WordCloud(width=800, height=500, background_color='white', colormap='tab10').generate_from_frequencies(dict(keyword_counts))
                    fig, ax = plt.subplots(); ax.imshow(wc); ax.axis('off'); st.pyplot(fig)
                else:
                    st.info("데이터가 부족하여 기본 브랜드 키워드를 활용합니다.")
            
            with col2:
                st.subheader(f"✍️ Optimized Copies for {market_choice}")
                for i, ad in enumerate(ads):
                    with st.container():
                        st.info(f"**Option {i+1}**\n\n**[{market_choice}]** {ad['target']}\n\n**[한국어 해석]** {ad['ko']}")

            st.divider()
            st.subheader("💡 Market Insight")
            main_kw = top_keywords[0] if top_keywords else brand_input
            cat_names = {"sun": "자외선 차단", "moist": "수분 공급", "cushion": "밀착 커버", "cleansing": "딥 클렌징", "soothing": "피부 진정", "default": "기본 케어"}
            st.success(f"{market_choice} 시장의 핵심 키워드는 **'{main_kw}'**이며, **'{cat_names.get(cat_key)}'** 속성 중심의 카피가 가장 높은 효율을 보일 것으로 예측됩니다.")