"""Dados da loja que aparecem no site. Altere só aqui.

DOCUMENTO e ENDERECO são exigidos de loja virtual (Decreto 7.962/2013).
Enquanto estiverem vazios, o site não mostra essas linhas.
Tudo o que for escrito aqui fica público, inclusive no GitHub.
"""

LOJA = {
    "nome": "Bueno TEC",
    "responsavel": "Leonardo",   # nome completo ou razão social
    "documento": "54.597.627/0001-09",     # CNPJ ou CPF
    "endereco": "",      # rua, número, cidade, estado e CEP
    "telefone": "(45) 99807-6217",
    "whatsapp": "5545998076217",
    "email": "buenor877@gmail.com",
    # Prazo de envio usado quando o produto não tem um prazo próprio (dias úteis)
    "prazo_padrao": 10,
    # Código do "Web Analytics" da Cloudflare (painel da Cloudflare > Analytics > Web Analytics).
    # Vazio = sem contador de visitas. Esse código é público, não é senha.
    "cloudflare_analytics": "",
}
