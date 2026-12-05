// Dados de exemplo do modo demonstração (sem servidor). Nada aqui é real:
// grupos, convites e números são fictícios.
(function () {
  function pad(n) { return (n < 10 ? '0' : '') + n; }
  function fmt(d) { return d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate()) + ' ' + pad(d.getHours()) + ':' + pad(d.getMinutes()); }
  function diasAtras(dias, hora, min) { var d = new Date(); d.setDate(d.getDate() - dias); d.setHours(hora, min || 0, 0, 0); return fmt(d); }

  var MSG_RODAPE = '\n\n_Preço e estoque podem mudar a qualquer momento. Confira no site antes de comprar._';

  var categorias = [
    { id: 'casa', nome: 'Casa', ordem: 1 },
    { id: 'tenis', nome: 'Tênis', ordem: 2 },
    { id: 'perfumes', nome: 'Perfumes', ordem: 3 }
  ];

  var grupos = [
    { id: 'g-casa', categoria_id: 'casa', nome: 'Etiqueta Amarela Casa', convite: 'https://chat.whatsapp.com/EXEMPLO-CASA', limite_dia: 5, membros: 412 },
    { id: 'g-tenis', categoria_id: 'tenis', nome: 'Etiqueta Amarela Tênis', convite: 'https://chat.whatsapp.com/EXEMPLO-TENIS', limite_dia: 4, membros: 186 },
    { id: 'g-perfumes', categoria_id: 'perfumes', nome: 'Etiqueta Amarela Perfumes', convite: 'https://chat.whatsapp.com/EXEMPLO-PERFUMES', limite_dia: 3, membros: 97 },
    { id: 'g-geral', categoria_id: '', nome: 'Etiqueta Amarela Geral', convite: 'https://chat.whatsapp.com/EXEMPLO-GERAL', limite_dia: 6, membros: 655 }
  ];

  // Ofertas esperando aprovação (as da POC).
  var ofertas = [
    {
      id: 'of-001', criado_em: diasAtras(0, 15, 0), status: 'pendente', decidido_em: '', origem: 'bot', categoria_id: 'casa', grupos: ['g-casa'],
      produto: 'Jogo De Jantar 10 Peças Ryo Maresia', vendedor: 'Oxford', loja_oficial: 'sim', estrelas: '4.9', vendas: '+1000',
      preco_pix: '254.91', preco_anterior: '329.89', desconto_pct: '22', link: 'https://meli.la/1Vs4Y8F',
      imagem: 'https://http2.mlstatic.com/D_NQ_NP_956800-MLA105087248712_012026-P.webp',
      mensagem: '🔥 *OFERTA DO DIA* 🔥\n\n🍽️ *Jogo De Jantar 10 Peças Ryo Maresia*\n\n🏪 Vendido por *Oxford* (Loja oficial ✅)\n⭐ 4.9 · +1000 vendidos\n\n~R$ 329,89~ 💰 *R$ 254,91 no Pix* (22% OFF)\n💳 ou R$ 299,90 em 6x R$ 49,98 sem juros\n🎟️ R$ 237,91 com cupom\n🚚 Frete grátis\n\n🛒 Compre aqui: https://meli.la/1Vs4Y8F' + MSG_RODAPE
    },
    {
      id: 'of-002', criado_em: diasAtras(0, 20, 10), status: 'pendente', decidido_em: '', origem: 'grupo', categoria_id: 'casa', grupos: ['g-casa', 'g-geral'],
      produto: 'Cesto Roupa Bambu Retangular Dobrável Eps-3903 Com Tampa Alças 60l Bege', vendedor: '', loja_oficial: 'nao', estrelas: '4.7', vendas: '+10mil',
      preco_pix: '47.99', preco_anterior: '129.9', desconto_pct: '63', link: 'https://meli.la/2Rh9Xoq',
      imagem: 'https://http2.mlstatic.com/D_NQ_NP_838061-MLA106576671027_022026-P.webp',
      mensagem: '🔥 *OFERTA DO DIA* 🔥\n\n🧺 *Cesto Roupa Bambu Retangular Dobrável Eps-3903 Com Tampa Alças 60l Bege*\n\n⭐ 4.7 · +10mil vendidos\n\n~R$ 129,90~ 💰 *R$ 47,99* (63% OFF)\n🚚 Frete grátis\n\n🛒 Compre aqui: https://meli.la/2Rh9Xoq' + MSG_RODAPE
    },
    {
      id: 'of-003', criado_em: diasAtras(0, 20, 12), status: 'pendente', decidido_em: '', origem: 'bot', categoria_id: 'casa', grupos: ['g-casa'],
      produto: 'Frigideira de Cerâmica Luxena 24cm Antiaderente Para Indução e Fogão a Gás Não Gruda Sem Óleo Cor Cinza', vendedor: 'Alpha Ecom', loja_oficial: 'sim', estrelas: '4.8', vendas: '+1000',
      preco_pix: '59.9', preco_anterior: '149.9', desconto_pct: '60', link: 'https://meli.la/1CyugSc',
      imagem: 'https://http2.mlstatic.com/D_NQ_NP_603757-MLA115150743930_082026-P.webp',
      mensagem: '🔥 *OFERTA DO DIA* 🔥\n\n🍳 *Frigideira de Cerâmica Luxena 24cm Antiaderente Para Indução e Fogão a Gás Não Gruda Sem Óleo Cor Cinza*\n\n🏪 Vendido por *Alpha Ecom* (Loja oficial ✅)\n⭐ 4.8 · +1000 vendidos\n\n~R$ 149,90~ 💰 *R$ 59,90* (60% OFF)\n🚚 Frete grátis\n\n🛒 Compre aqui: https://meli.la/1CyugSc' + MSG_RODAPE
    }
  ];

  // Histórico fictício de publicações para o Desempenho.
  var historico = [
    ['Air Fryer 4L Digital', 'g-casa', 1, 20], ['Kit Potes Herméticos 10 peças', 'g-casa', 2, 12], ['Organizador de Gaveta', 'g-casa', 3, 20],
    ['Jogo de Toalhas 5 peças', 'g-casa', 5, 18], ['Panela de Pressão 4,5L', 'g-casa', 9, 20], ['Luminária de Mesa LED', 'g-geral', 2, 20],
    ['Tênis de Corrida Amortecido', 'g-tenis', 1, 19], ['Tênis Casual Couro', 'g-tenis', 4, 20], ['Chinelo Slide', 'g-tenis', 12, 12],
    ['Perfume Masculino 100ml', 'g-perfumes', 2, 21], ['Body Splash 200ml', 'g-perfumes', 6, 20]
  ];
  var publicacoes = [];
  historico.forEach(function (h, i) {
    var id = 'of-h' + (i + 1);
    ofertas.push({ id: id, origem: i % 3 ? 'bot' : 'grupo', criado_em: diasAtras(h[2], h[3] - 2), status: 'sim', decidido_em: diasAtras(h[2], h[3] - 1),
      categoria_id: (grupos.filter(function (g) { return g.id === h[1]; })[0] || {}).categoria_id || '', grupos: [h[1]],
      produto: h[0], vendedor: '', loja_oficial: 'nao', estrelas: '', vendas: '', preco_pix: '', preco_anterior: '', desconto_pct: '',
      link: '', imagem: '', mensagem: '*' + h[0] + '*' });
    publicacoes.push({ id: 'pub-h' + (i + 1), oferta_id: id, grupo_id: h[1], agendado_para: diasAtras(h[2], h[3]), publicado_em: diasAtras(h[2], h[3]) });
  });

  // Entradas e saídas fictícias (determinísticas) nos últimos 30 dias.
  var eventos = [];
  var perfil = { 'g-casa': [4, 1], 'g-tenis': [5, 1], 'g-perfumes': [1, 1], 'g-geral': [3, 1] };
  Object.keys(perfil).forEach(function (gid, gi) {
    for (var dia = 0; dia < 30; dia++) {
      var semente = (dia * 7 + gi * 13) % 10;
      var entradas = Math.max(0, perfil[gid][0] - (semente % 4));
      var saidas = semente % 5 === 0 ? perfil[gid][1] + 1 : (semente % 3 === 0 ? perfil[gid][1] : 0);
      for (var e = 0; e < entradas; e++) eventos.push({ grupo_id: gid, tipo: 'entrou', em: diasAtras(dia, 9 + (e * 3) % 12, 15) });
      for (var s = 0; s < saidas; s++) eventos.push({ grupo_id: gid, tipo: 'saiu', em: diasAtras(dia, 20, 25 + s * 5) });
    }
  });

  // O que o leitor de links "devolveria" para alguns links de exemplo (fictícios, só na demonstração).
  var catalogoDemo = {
    'https://meli.la/DEMO-GARRAFA': { produto: 'Garrafa Térmica Inox 1 Litro Parede Dupla', vendedor: 'Loja Exemplo', loja_oficial: 'sim', estrelas: '4.8', vendas: '+5mil',
      preco_pix: '39.9', preco_anterior: '79.9', frete: 'Frete grátis', imagem: '', categoria_id: 'casa' },
    'https://meli.la/DEMO-TENIS': { produto: 'Tênis Casual Masculino Lona', vendedor: '', loja_oficial: 'nao', estrelas: '4.5', vendas: '+500',
      preco_pix: '149.9', preco_anterior: '', frete: '', imagem: '', categoria_id: 'tenis' },
    'https://meli.la/DEMO-FONE': { produto: 'Fone de Ouvido Bluetooth com Microfone', vendedor: 'Loja Exemplo', loja_oficial: 'nao', estrelas: '4.3', vendas: '+1000',
      preco_pix: '59.9', preco_anterior: '99.9', frete: 'Frete grátis', imagem: '', categoria_id: '' },
    'https://meli.la/1CyugSc': { produto: 'Frigideira de Cerâmica Luxena 24cm Antiaderente Para Indução e Fogão a Gás Não Gruda Sem Óleo Cor Cinza', vendedor: 'Alpha Ecom', loja_oficial: 'sim',
      estrelas: '4.8', vendas: '+1000', preco_pix: '59.9', preco_anterior: '149.9', frete: 'Frete grátis', imagem: 'https://http2.mlstatic.com/D_NQ_NP_603757-MLA115150743930_082026-P.webp', categoria_id: 'casa' }
  };

  window.MOCK_DADOS = { categorias: categorias, grupos: grupos, ofertas: ofertas, publicacoes: publicacoes, eventos: eventos, catalogoDemo: catalogoDemo };
})();
