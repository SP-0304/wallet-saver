from flask import Flask, render_template, request
import requests
import time # 캐싱을 위한 시간 모듈 추가

app = Flask(__name__)
EX_RATE = 1380

# 💰 [비즈니스] 수익화 (어필리에이트) 아이디 입력란
AFFILIATE_ID = "YOUR_AFFILIATE_ID" 

# 🛡️ [안정성] 5분 캐싱(Caching) 시스템
CACHE = {}
CACHE_TTL = 300 # 300초(5분) 동안 데이터 기억

# 🇰🇷 스팀 평가 영문 -> 한글 완벽 번역 사전
REVIEW_TRANS = {
    "Overwhelmingly Positive": "압도적으로 긍정적",
    "Very Positive": "매우 긍정적",
    "Positive": "긍정적",
    "Mostly Positive": "대체로 긍정적",
    "Mixed": "복합적",
    "Mostly Negative": "대체로 부정적",
    "Negative": "부정적",
    "Very Negative": "매우 부정적",
    "Overwhelmingly Negative": "압도적으로 부정적"
}

def get_cached_data(url):
    """URL을 요청할 때, 5분 안에 요청했던 거면 기억해둔 걸 바로 꺼내주는 함수"""
    now = time.time()
    if url in CACHE and now - CACHE[url]['time'] < CACHE_TTL:
        print("⚡ 캐시에서 빛의 속도로 불러옴!")
        return CACHE[url]['data']
    
    # 캐시에 없으면 새로 API 요청
    try:
        response = requests.get(url, timeout=10)
        data = response.json()
        CACHE[url] = {'time': now, 'data': data} # 기억해두기
        print("🌐 새로 API에서 가져옴!")
        return data
    except Exception as e:
        print(f"API 요청 에러: {e}")
        return None

@app.route('/')
def index():
    search_query = request.args.get('search', '').strip()
    sort_by = request.args.get('sort', 'DealRating') 
    page = int(request.args.get('page', 1))
    api_page = page - 1 
    
    sort_map = {
        'DealRating': 'Deal Rating', 
        'Savings': 'Savings',        
        'Reviews': 'Reviews',         
        'Price': 'Price',
        'Recent': 'Release'
    }
    api_sort = sort_map.get(sort_by, 'Deal Rating')

    url = f"https://www.cheapshark.com/api/1.0/deals?storeID=1&pageSize=24&pageNumber={api_page}"
    
    if search_query:
        url += f"&title={search_query}&sortBy=Reviews"
    else:
        url += f"&sortBy={api_sort}&onSale=1"
        
    data = get_cached_data(url)
    
    results = []
    if data:
        for deal in data:
            steam_app_id = deal.get('steamAppID')
            img_url = f"https://shared.fastly.steamstatic.com/store_item_assets/steam/apps/{steam_app_id}/header.jpg" if steam_app_id else deal.get('thumb')
            
            sale_price = float(deal.get('salePrice', 0))
            normal_price = float(deal.get('normalPrice', 0))
            
            # 스팀 평가 정보 가져오기 및 한글 번역 적용
            steam_rating = deal.get('steamRatingPercent', '0')
            raw_rating_text = deal.get('steamRatingText', '평가 없음')
            kr_rating_text = REVIEW_TRANS.get(raw_rating_text, raw_rating_text) # 사전에 없으면 원본 출력
            
            # 수익화 링크 적용 (만약 어필리에이트 시스템이 적용된다면 이 URL 구조가 바뀝니다)
            deal_url = f"https://store.steampowered.com/app/{steam_app_id}" if steam_app_id else f"https://www.cheapshark.com/redirect?dealID={deal.get('dealID')}"
            
            results.append({
                "title": deal.get('title', ''),
                "img": img_url,
                "sale_price_usd": f"${sale_price:.2f}", 
                "sale_price_krw": f"약 {int(sale_price * EX_RATE):,}원", 
                "normal_price_usd": f"${normal_price:.2f}",
                "cut": int(float(deal.get('savings', 0))),
                "steam_rating": int(steam_rating) if steam_rating else 0,
                "steam_rating_text": kr_rating_text, # 번역된 텍스트 전송
                "url": deal_url
            })
            
    return render_template('index.html', games=results, current_search=search_query, current_sort=sort_by, current_page=page)

if __name__ == '__main__':
    app.run(debug=True, port=5000)