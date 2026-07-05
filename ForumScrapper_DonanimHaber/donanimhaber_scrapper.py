import pandas as pd
import os
import re
import html
from bs4 import BeautifulSoup
import requests
from datetime import datetime, timedelta

def temiz_metin_olustur(ham_metin):
    # "x kullanıcısına yanıt" 
    metin = re.sub(r'(?is)^[\s\n]*.*?kullanıcısına yanıt\s*', '', ham_metin)    
    # Master Regex
    yasakli_ifadeler = r'(?i)(abone\s*ol|alıntıları\s*göster|videoyu\s*göremiyorum|anasayfa\s*görünümüne\s*geç|bu\s*mesaj\s*silindi)'
    metin = re.sub(yasakli_ifadeler, '', metin)
    
    # Özel Etiketler (< Bu ileti... >)
    metin = re.sub(r'<[^>]*?(atıldı|değiştirildi|yollandı|mobil)[^>]*?>', '', metin)
    
    # Emojileri Silme
    metin = re.sub(r'[\U00010000-\U0010ffff]', '', metin)
    metin = re.sub(r'(?::|;|=)(?:-)?(?:\)|D|d|\(|P|p|/|\|)', '', metin)

    # Linkler ve Etiketler
    metin = re.sub(r'(http|https)://\S+', '', metin)
    metin = re.sub(r'@\w+', '', metin)
    # HTML Karakterlerini 
    metin = html.unescape(metin)
    # Gereksiz Boşluklar ve Satır Sonları
    metin = re.sub(r'\s+', ' ', metin).strip()
    return metin

def forum_verilerini_kaydet(url, dosya_yolu, arac_adi, baslik):
    try:
        headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
        response = requests.get(url, headers=headers, timeout=15)
        soup = BeautifulSoup(response.content, 'html.parser')

        articles = soup.find_all('article')
        sayfa_verileri = []

        for art in articles:
            # Alıntılar ve blackquote 
            info_span = art.find('span', class_='info')
            if info_span: info_span.decompose()

            icerik_div = art.find('div', class_='icerik')
            if not icerik_div: continue
            
            for b in icerik_div.find_all('blockquote'):
                b.decompose()

            
            ham_metin = icerik_div.get_text(separator=' ')
            temiz_yorum = temiz_metin_olustur(ham_metin)

            # Boyut Kontrolü
            if 70 <= len(temiz_yorum) <= 1500:
                sayfa_verileri.append({
                    'AracAdi': arac_adi,
                    'Baslik': baslik,
                    'Yorum': temiz_yorum,
                })

        if not sayfa_verileri:
            return "Kriterlere uygun yeni veri bulunamadı."

        df = pd.DataFrame(sayfa_verileri)
        file_exists = os.path.isfile(dosya_yolu)
        df.to_csv(dosya_yolu, mode='a', index=False, header=not file_exists, encoding='utf-8-sig', sep=';')
        
        return f"{len(sayfa_verileri)} adet uygun yorum kaydedildi."

    except Exception as e:
        return f"Hata: {str(e)}"