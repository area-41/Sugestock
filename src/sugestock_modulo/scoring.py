def calcular_score_e_dados(ticker, data, info):
    score = 0
    detalhes = {}
    
    last_row = data.iloc[-1]
    close = last_row['Close']
    
    # 1. Tendência (Max 25 pts)
    if close > last_row['MM200']:
        score += 25
        detalhes['tendencia'] = 'Alta (Acima da MM200)'
    elif close > last_row['MM50']:
        score += 15
        detalhes['tendencia'] = 'Neutra/Alta (Acima da MM50)'
    else:
        detalhes['tendencia'] = 'Baixa (Abaixo das Médias)'
        
    # 2. Volume (Max 15 pts)
    media_volume = data['Volume'].tail(20).mean()
    vol_atual = last_row['Volume']
    var_vol = ((vol_atual - media_volume) / (media_volume + 1e-9)) * 100
    detalhes['var_volume'] = var_vol
    if var_vol > 20:
        score += 15
    elif var_vol > 0:
        score += 10
        
    # 3. IFR/RSI (Max 10 pts)
    rsi = last_row['RSI']
    detalhes['ifr'] = rsi
    if 40 <= rsi <= 65:
        score += 10
    elif rsi < 40:
        score += 7
    else:
        score += 3

    # 4. MACD (Max 10 pts)
    macd_status = "Compra" if last_row['MACD'] > last_row['Signal_Line'] else "Venda"
    detalhes['macd'] = macd_status
    if macd_status == "Compra":
        score += 10
        
    # 5. Alinhamento de Médias Móveis (Max 15 pts)
    if last_row['MM20'] > last_row['MM50']:
        score += 15
    elif close > last_row['MM20']:
        score += 8
        
    # 6. Fundamentos (Max 15 pts)
    pl = info.get('trailingPE', 0)
    pvp = info.get('priceToBook', 0)
    dy = info.get('dividendYield', 0) * 100 if info.get('dividendYield') else 0
    roe = info.get('returnOnEquity', 0) * 100 if info.get('returnOnEquity') else 0
    div_ebitda = info.get('enterpriseToEbitda', 0)
    
    detalhes.update({'pl': pl, 'pvp': pvp, 'dy': dy, 'roe': roe, 'div_ebitda': div_ebitda})
    
    if 2 < pl < 15: score += 5
    if 0.5 < pvp < 2.5: score += 4
    if dy > 5: score += 4
    if roe > 12: score += 2

    # 7. Volatilidade / Beta (Max 10 pts)
    beta = info.get('beta', 1.0)
    detalhes['beta'] = beta
    if beta is not None and beta < 1.3:
        score += 10
    else:
        score += 5
        
    if score >= 90: rec, emoji = "COMPRA FORTE", "🟢"
    elif score >= 80: rec, emoji = "COMPRA", "🟢"
    elif score >= 65: rec, emoji = "MANTER", "🟡"
    elif score >= 50: rec, emoji = "ATENÇÃO / REALIZAR LUCRO", "🟠"
    else: rec, emoji = "VENDA / EVITAR", "🔴"
        
    detalhes['score'] = score
    detalhes['recomendacao'] = rec
    detalhes['emoji'] = emoji
    
    return detalhes