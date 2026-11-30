// Configuração COMUM do criativo "Com ou Sem Barba?" (Qoves BR).
// Vale para todas as variantes; cada variante (variantes/<nome>/config.js) só traz o que muda:
//   window.CFG = variante({ comEmCima: true });
// Base: short Qoves W5rgy66LMj8. Narração: ElevenLabs Lucas (comum/audio/voz_eleven.mp3).

// junta a base com o que a variante muda (objetos são mesclados; listas e valores são trocados)
window.variante = function (o) {
  const junta = (a, b) => {
    if (!b || typeof b !== 'object' || Array.isArray(b)) return b === undefined ? a : b;
    const r = Object.assign({}, a);
    for (const k in b) r[k] = (a && typeof a[k] === 'object' && !Array.isArray(a[k])) ? junta(a[k], b[k]) : b[k];
    return r;
  };
  return junta(window.CFG_BASE, o || {});
};

window.CFG_BASE = {
  comEmCima: false,   // gancho: true = com barba em cima e sem barba embaixo (a sem barba sai por baixo)

  // áudio (lido pelas ferramentas em Python): pausa de suspense inserida depois de "barba?" [em s, duração s]
  // e grafias que o Whisper erra (legenda)
  audio: {
    pausa: [3.2, 1.0],
    corrige: {"monarque": "Monark", "Dickson": "Dixon", "Para": "Pra"},
  },
  // tempos em s (voz com +1,0 s de pausa depois de "barba?", começos de frase encaixados no áudio)
  T: {
    titulo: 1.45,        // "com ou sem barba?" (1,58)
    relogio: 3.0,        // fim de "barba?" (2,95): relógio cheio que esvazia, com tique-taque
    provavel: 4.4,       // "Provavelmente" (4,47): sem barba sai por cima, com barba vai ao centro
    ciencia: 6.45,       // "E isso tem explicação científica" (6,50): foto sobe e sai
    grade: 6.75,         // grade entra pelas laterais logo em seguida
    citacao: 7.1,        // a referência se decifra
    rotulos: 11.5,       // "tamanho da mandíbula" (11,6)
    homens: 15.8,        // "Eles fotografaram" (15,85): empurrão para a fileira de 3
    n37: 16.8,           // "37 homens" (16,84)
    barbeados: 18.3,     // "Primeiro barbeados" (18,33)
    cheia: 19.55,        // "depois com a barba cheia" (19,59): giro 3D
    mediram: 21.45,      // "Mediram" (21,47): empurrão para o rosto grande
    masc: 23.85,         // "masculinos" (23,92)
    mand: 25.15,         // "tamanho da mandíbula" (25,22)
    notas: 26.55,        // "Depois, pediram..." (26,60)
    resultado: 30.8,     // "O resultado?" (30,85): gráfico
    menor: 32.4,         // "a mandíbula menor" (32,46)
    aumenta: 33.78,      // "a barba aumenta muito" (33,82)
    forte: 36.45,        // "Já em quem tem uma mandíbula forte" (36,51)
    forteCirc: 37.4,     // "mandíbula" (37,44)
    igual: 39.62,        // "a barba quase não faz diferença" (39,68)
    maquiagem: 41.85,    // "Por isso dizem..." (41,92): gráfico encolhe, retrato sobe
    contrario: 45.3,     // "E o contrário também vale" (45,38)
    forte2: 47.45,       // "Se a sua mandíbula é forte" (47,52)
    raspa: 48.8,         // "raspa" (48,88): dissolve para barbeado
    mostra: 49.35,       // "e mostra"
    pergunta: 50.7,      // "Quer saber se a barba te favorece?" (50,77)
    cta: 52.7,           // "Faça sua análise facial completa" (52,78)
    clique: 54.85,       // "no link da bio" (54,88)
    fim: 56.5,
  },

  // efeitos sonoros (arquivo em audio/sfx/, tempo em s, volume). O original só tem o tique-taque do relógio.
  sfx: [["tique_a", 3.15, 0.12], ["tique_b", 3.35, 0.12], ["tique_a", 3.55, 0.12], ["tique_b", 3.75, 0.12], ["tique_a", 3.95, 0.12], ["tique_b", 4.15, 0.12]],

  // palavras da citação (frase "A barba é a maquiagem do homem"), tempo de cada uma
  citacaoPalavras: [['“A', 42.9], ['barba', 43.1], ['é', 43.44], ['a', 43.66], ['maquiagem', 43.9], ['do', 44.46], ['homem”', 44.72]],

  // paleta do rebranding: Terracota & Areia (#1F1410 #3B2A22 #8A5A44 #C4704F #ECD3C3 #F7EFE8 #FCF8F4)
  cores: {
    fundo: 'linear-gradient(90deg,#CF9E84 0%,#E4C6B2 52%,#F2E4D8 100%)', fundoSolido: '#E4C6B2',
    cartao: '#F7EFE8',          // cartões das fotos e caixa da citação
    texto: '#1F1410',           // texto dentro da caixa da citação
    tinta: '#3B2A22',           // textos, legendas, eixos, linhas sobre o fundo
    destaque: '#C4704F',        // círculos, setas, "mais atraente", botão clicado
    sobreFoto: '#FCF8F4',       // linhas de medida desenhadas em cima das fotos
    claro: '#FCF8F4',
    tag: 'rgba(59,42,34,.84)', tagTexto: '#F7EFE8',
  },

  // todos os textos que aparecem na tela (trocar aqui para outra versão/idioma)
  textos: {
    titulo: 'Com ou Sem Barba?',
    citacao: 'Dixson, B. J. W., Lee, A. J., Sherlock, J. M., & Talamas, S. N. (2017). Beneath the beard: do facial morphometrics influence the strength of judgments of men’s beardedness? Evolution and Human Behavior, 38(2), 164–174.\nhttps://doi.org/10.1016/j.evolhumbehav.2016.08.004',
    mandPequena: 'MANDÍBULA PEQUENA', mandGrande: 'MANDÍBULA GRANDE',
    homens: 'N = {n} HOMENS', barbeados: 'barbeados', barbaCheia: 'com barba cheia',
    tracos: 'TRAÇOS MASCULINOS', largura: 'LARGURA DA MANDÍBULA', nota: 'NOTA DE ATRATIVIDADE',
    graficoTitulo: 'A) Notas de atratividade', eixoY: 'Média (±1 EP)', eixoX: 'Tamanho da mandíbula',
    grande: 'Grande', pequena: 'Pequena', anoBarba: 'Barba cheia', anoBarbeado: 'Barbeado',
    maisAtraente: 'mais\natraente', quaseIgual: 'quase igual',
    mandForte: 'MANDÍBULA FORTE', aMostra: 'À MOSTRA',
    pergunta: 'A barba te favorece?', sem: 'SEM', com: 'COM',
    cta: 'Análise facial completa', botao: 'Link na bio',
  },

  marca: { nome: 'Guilherme Guariza', site: 'qoves.com', arroba: '@QOVESSTUDIO' },

  // pontos do rosto em % da foto (x, y)
  rostoGrande: {   // media/est_grande.png (490x746), barba cheia
    sobr: [[20, 40], [45, 41], [57, 41], [82, 40]],
    zigo: [[13, 55], [87, 55]],
    mandAng: [[12, 71], [88, 71]],
    contorno: [[8, 48], [10, 62], [14, 72], [25, 79], [50, 81.5], [75, 79], [86, 72], [90, 62], [92, 48]],
  },
  rostoForte: {    // media/grade_gra_sem.png (290x454), mandíbula grande, barbeado
    contorno: [[6, 45], [8, 58], [11, 68], [18, 76], [32, 82], [50, 84], [68, 82], [82, 76], [89, 68], [92, 58], [94, 45]],
  },

  // gráfico do estudo (Dixson et al., 2017, fig. A), valores lidos do gráfico original
  grafico: {
    barba: { grande: [45.3, 1.3], pequena: [47.6, 1.2] },
    barbeado: { grande: [44.0, 1.4], pequena: [38.2, 1.1] },
  },
};
