/* Configuracao do escritorio para a tela (carregada antes de tudo no index.html).
   Edite aqui quem e admin e quem e da equipe comercial; nada disso fica fixo no codigo.
   - admins: e-mails de login de quem ve tudo (CRM de todos, video gravado em teste etc.)
   - vendedores: equipe comercial. "nome" aparece nas metas e comissoes, "apelido" na saudacao,
     "email" e o login no sistema, "ramal" e o usuario do ramal na Telefonia (se houver).
   Os e-mails abaixo sao EXEMPLOS (dominio exemplo.com.br). Troque pelos logins reais no config/.env
   do servidor ou aqui, antes de ligar a tela para a equipe.
   Faya Barreiros Advocacia (Salvador/BA): a titular e o operacional sao admin e atendem o comercial
   ate haver SDR. OAB/BA 64.723 e OAB/SP 308.385 (titular). */
window.ESC_CONFIG = {
  escritorio: "Faya Barreiros Advocacia",
  cidade: "Salvador/BA",
  admins: ["titular@exemplo.com.br", "operacional@exemplo.com.br"],
  vendedores: [
    { nome: "Dra. Faya Milla M. M. Barreiros", apelido: "Faya", email: "titular@exemplo.com.br" },
    { nome: "João Vitor", apelido: "João", email: "operacional@exemplo.com.br" }
  ],
  ramais_admin: ["titular"],
  video_gravado_teste: [],  /* vazio = vale para os admins */
  financeiro_ids: [1, 2]    /* exemplo: ids de usuario que veem o bloco financeiro da tarefa (1 = titular, 2 = operacional; ver ESC_USUARIO_TITULAR_ID / ESC_USUARIO_OPERACIONAL_ID) */
};
