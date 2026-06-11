import pandas as pd
import streamlit as st

# 1. ページ設定と3COINS風カスタムUI（カラー・フォントのみ適用）
st.set_page_config(page_title="VersionC 競馬予想アプリ 🐴", layout="wide")

st.markdown("""
    <style>
        @import url('https://fonts.googleapis.com/css2?family=M+PLUS+Rounded+1c:wght@400;700&display=swap');
        
        html, body, [data-testid="stAppViewContainer"] {
            font-family: 'M PLUS Rounded 1c', sans-serif !important;
            background-color: #FDF8F5 !important; /* 温かみのあるアイボリー */
            color: #5A4B41 !important; /* 優しいダークブラウン */
        }
        
        [data-testid="stSidebar"] {
            background-color: #E9D5CA !important; /* くすみピンクベージュ */
        }
        
        h1, h2, h3 {
            color: #5A4B41 !important;
            font-weight: 700 !important;
        }
        
        /* ボタン：3COINS風セージグリーン */
        .stButton>button {
            background-color: #C8D7C4 !important;
            color: #5A4B41 !important;
            border-radius: 20px !important;
            border: none !important;
            font-weight: bold !important;
            padding: 10px 24px !important;
            box-shadow: 0 4px 6px rgba(0,0,0,0.05) !important;
            transition: all 0.3s ease !important;
        }
        .stButton>button:hover {
            background-color: #B4C4B0 !important;
            transform: translateY(-2px);
        }
        
        [data-testid="stMetricValue"] {
            color: #B4846C !important;
            font-size: 2rem !important;
            font-weight: 700 !important;
        }
        
        .stAlert {
            background-color: #fff !important;
            border: 1px solid #E9D5CA !important;
            border-radius: 15px !important;
        }
    </style>
""", unsafe_allow_html=True)

# アプリタイトル
st.title("🐴 競馬予想アプリ（VersionC） 🐴")
st.markdown("### 条件を設定して、最適なレース予想をシミュレーションします")
st.divider()

# 2. データの読み込み
@st.cache_data
def load_data():
    try:
        df = pd.read_csv("horses_v2.csv", encoding="cp932")
    except Exception:
        try:
            df = pd.read_csv("horses_v2.csv", encoding="utf-8-sig")
        except Exception:
            st.error("ファイルを読み込めませんでした。'horses_v2.csv' が正しいディレクトリにあるか確認してください。")
            return None

    # データクレンジング
    df.columns = df.columns.str.strip()
    for col in df.columns:
        if df[col].dtype == "object":
            df[col] = df[col].astype(str).str.strip()
    return df

df_horses = load_data()

if df_horses is not None:
    # サイドバーの入力エリア
    st.sidebar.header("📋 予想条件設定")
    
    racecourse_labels = ["東京競馬場", "京都競馬場", "新潟競馬場"]
    selected_course = st.sidebar.selectbox("🏟️ 競馬場を選択", racecourse_labels)
    
    course_map = {
        "東京競馬場": "東京11R",
        "京都競馬場": "京都11R",
        "新潟競馬場": "新潟11R"
    }
    target_race = course_map[selected_course]

    bet_type = st.sidebar.selectbox(
        "💰 買い方タイプ",
        ["初心者向け", "安定重視", "バランス", "高配当狙い"]
    )

    focus_point = st.sidebar.selectbox(
        "⭐ 注目ポイント",
        ["騎手", "最近の成績", "コース適性", "人気", "おまかせ"]
    )

    # 3. 予想ロジック
    if st.sidebar.button("🎉 予想をスタートする！", use_container_width=True):
        
        race_df = df_horses[df_horses['race'] == target_race].copy()
        
        # データフォールバック対策
        if race_df.empty:
            available_races = df_horses['race'].unique()
            if len(available_races) > 0:
                fallback_race = available_races[0]
                st.sidebar.warning(f"⚠️ {target_race}のデータが存在しないため、データが確認できた『{fallback_race}』で代替して予想を計算します。")
                race_df = df_horses[df_horses['race'] == fallback_race].copy()
                target_race = fallback_race
            else:
                st.error("CSVファイル内に有効なレースデータが見つかりません。")
                st.stop()

        st.success(f"📈 {target_race} のデータ分析が完了しました。")

        # 注目ポイントに応じたスコア列と文言の決定
        score_column = "recent_score"
        reason_text = "最近の成績が非常に優秀な数値を示しています"
        
        if focus_point == "騎手":
            score_column = "jockey_score"
            reason_text = "該当コースにおいて高い勝利数を誇る騎手が騎乗しています"
        elif focus_point == "最近の成績":
            score_column = "recent_score"
            reason_text = "近走の走破時計および着順が非常に安定しています"
        elif focus_point == "コース適性":
            score_column = "course_score"
            reason_text = "今回の舞台となる距離・トラック条件との相性が抜群です"
        elif focus_point == "人気":
            score_column = "popularity_score"
            reason_text = "オッズおよび支持率が上位を占めており、信頼度が高いです"
        elif focus_point == "おまかせ":
            check_cols = ['jockey_score', 'recent_score', 'course_score', 'popularity_score']
            for c in check_cols:
                if c in race_df.columns:
                    race_df[c] = pd.to_numeric(race_df[c], errors='coerce').fillna(50)
            available_cols = [c for c in check_cols if c in race_df.columns]
            if available_cols:
                race_df['custom_score'] = race_df[available_cols].mean(axis=1)
                score_column = 'custom_score'
            reason_text = "総合的な実力パラメーターが平均して高い実力馬です"

        # スコア計算
        final_scores = []
        for idx, row in race_df.iterrows():
            def get_safe_value(col_name):
                if col_name in row and pd.notna(row[col_name]):
                    try:
                        return float(row[col_name])
                    except ValueError:
                        return 50.0
                return 50.0

            base_score = get_safe_value(score_column)
            pop_score = get_safe_value('popularity_score')
            rec_score = get_safe_value('recent_score')

            type_reason = ""
            if bet_type == "初心者向け":
                final_score = base_score * 0.7 + pop_score * 0.3
                type_reason = "人気と実力のバランスが取れており、軸馬として推奨されます"
            elif bet_type == "安定重視":
                final_score = base_score * 0.6 + rec_score * 0.4
                type_reason = "大崩れするリスクが低く、手堅い入着が期待されます"
            elif bet_type == "バランス":
                final_score = base_score
                type_reason = "能力の裏付けがあり、配当妙味も適度に含まれる構成です"
            elif bet_type == "高配当狙い":
                final_score = base_score * 0.6 + (100.0 - pop_score) * 0.4
                type_reason = "上位人気ではないものの、展開次第で一発が狙える穴馬候補です"
                
            final_scores.append((final_score, type_reason, row))

        # ソート
        final_scores.sort(key=lambda x: x[0], reverse=True)
        top_3 = final_scores[:3]

        # 4. 結果表示
        st.subheader(f"📊 {target_race} 予想ランキング")
        st.divider()

        # 【厳選】順位ごとの競走馬写真（確実にアクセス可能なID固定URL）
        rank_images = {
            1: "https://images.unsplash.com/photo-1534447677768-be436bb09401?auto=format&fit=crop&w=600&q=80", # 1位：芝を走る馬
            2: "https://images.unsplash.com/photo-1598974357801-cbca100e65d3?auto=format&fit=crop&w=600&q=80", # 2位：パドックの馬
            3: "https://images.unsplash.com/photo-1605256585681-455837661b18?auto=format&fit=crop&w=600&q=80"  # 3位：正面を向く競走馬
        }

        for rank, (score, type_reason, horse) in enumerate(top_3, start=1):
            rank_emoji = "🥇" if rank == 1 else "🥈" if rank == 2 else "🥉"
            
            try:
                h_num = int(float(horse.get('horse_number', rank)))
            except Exception:
                h_num = horse.get('horse_number', rank)
            
            h_name = horse.get('horse_name', '競走馬')

            col_img, col_txt = st.columns([1, 2])
            
            with col_img:
                st.image(rank_images[rank], use_container_width=True)
                
            with col_txt:
                st.markdown(f"### {rank_emoji} 第{rank}位 ： {h_num}番 **{h_name}**")
                st.metric(label="📊 総合評価スコア", value=f"{int(score)} 点")
                st.write("**【選出理由】**")
                st.write(f"・{reason_text}")
                st.write(f"・{type_reason}")
                
            st.divider()
            
    else:
        st.info("👈 左側のサイドバーメニューから「競馬場」「買い方タイプ」「注目ポイント」を選択し、『🎉 予想をスタートする！』ボタンを押してください。")
        
        st.write("### 📌 レース場・発走ゲート状況")
        
        col_gate, col_track = st.columns(2)
        with col_gate:
            # 【修正】完全に競馬の発走ゲート・スタートシーンの固定写真
            st.image(
                "https://images.unsplash.com/photo-1568992688065-536aad8a12f6?auto=format&fit=crop&w=600&q=80",
                caption="競馬場 発走ゲート",
                use_container_width=True
            )
        with col_track:
            # 【修正】競馬場の緑の芝トラック・本馬場の固定写真
            st.image(
                "https://images.unsplash.com/photo-1504280390367-361c6d9f38f4?auto=format&fit=crop&w=600&q=80",
                caption="本馬場・芝トラックコース",
                use_container_width=True
            )