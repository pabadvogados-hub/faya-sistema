"""Modulo de Atendimento (WhatsApp + IA + CRM) do Sistema Web Faya Barreiros.

Substitui o Atende Direito por uma solucao propria:
  - WhatsApp via Z-API (multi-numero)
  - IA (Claude) como primeiro atendimento: triagem do funil previdenciário e, se ligada, recepção de segurados
  - Inbox + CRM/funil, atendidos pela equipe (login por pessoa)

Roda 24/7 na VPS (systemd), independente de PC ligado.
"""
