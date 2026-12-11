// Dados de exemplo do modo demonstração (sem servidor). Nada aqui é real:
// grupos, convites e números são fictícios.
(function () {
  function pad(n) { return (n < 10 ? '0' : '') + n; }
  function fmt(d) { return d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate()) + ' ' + pad(d.getHours()) + ':' + pad(d.getMinutes()); }
  function diasAtras(dias, hora, min) { var d = new Date(); d.setDate(d.getDate() - dias); d.setHours(hora, min || 0, 0, 0); return fmt(d); }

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

  // Sem ofertas de exemplo: a fila de Aprovar recebe só as ofertas reais do bot (bot-ofertas.js)
  // e as coladas em "+ Colar link".
  var ofertas = [];
  var publicacoes = [];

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
