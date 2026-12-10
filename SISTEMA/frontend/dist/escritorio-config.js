/* Configuracao do escritorio para a tela (carregada antes de tudo no index.html).
   Edite aqui quem e admin e quem e da equipe comercial; nada disso fica fixo no codigo.
   - admins: e-mails de login de quem ve tudo (CRM de todos, video gravado em teste etc.)
   - vendedores: equipe comercial. "nome" aparece nas metas e comissoes, "apelido" na saudacao,
     "email" e o login no sistema, "ramal" e o usuario do ramal na Telefonia (se houver).
   Faya Barreiros Advocacia: os dois socios sao admin e atendem o comercial ate haver SDR. */
window.ESC_CONFIG = {
  escritorio: "Faya Barreiros Advocacia",
  cidade: "Salvador/BA",
  admins: ["fayabarreiros@gmail.com", "equipe@exemplo.com.br"],
  vendedores: [
    { nome: "Dra. Faya Milla M. M. Barreiros", apelido: "Soares", email: "fayabarreiros@gmail.com" },
    { nome: "Colaboradora (a definir)", apelido: "Santos", email: "equipe@exemplo.com.br" }
  ],
  ramais_admin: ["titular"],
  video_gravado_teste: [],  /* vazio = vale para os admins */
  financeiro_ids: [1, 3]    /* ids de usuario que veem o bloco financeiro da tarefa (1 = Dr. Soares, 3 = Dr. Santos) */
};
