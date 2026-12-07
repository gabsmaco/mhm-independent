# Portal de suporte — protótipo local
Camada SQLite independente, sem servidor HTTP ou publicação. Cria protocolo aleatório e token secreto de consulta (armazenado apenas como SHA-256). Consulta retorna estado e metadados mínimos. Não registrar o token em logs nem em URLs. Dados de testes fictícios. Ainda não utilizar com clientes.

Próximo: interface responsiva, POST com limites e CSRF, autenticação administrativa, histórico, FAQ, downloads com hash, anexos restritos e política de retenção. Implantação somente após revisão de segurança, HTTPS e autorização. Nenhuma dependência adicional.

## Protótipo HTTP local (0.30)
Na raiz do projeto execute `python -m portal.web --db tickets.sqlite` e abra http://127.0.0.1:8765/ no mesmo computador. Interface responsiva, criação e consulta por protocolo/token via POST. Guarde o token: não existe recuperação de token. Não coloque dados reais nesta fase. Não exponha a porta, não use proxy público: HTTPServer é apenas protótipo local, sem TLS, autenticação administrativa, rate limiting, anexos, gestão de sessões ou proteção contra clientes lentos. Não foi testado em celular físico. O banco contém texto pessoal sem criptografia própria; proteja permissões e backups. Não há publicação.

### Atendimento local (ciclo 32)
Com o banco existente, em terminal de operador autorizado:

    python -m portal.admin --db tickets.sqlite list
    python -m portal.admin --db tickets.sqlite respond PROTOCOLO atendimento "Em análise"

O status e a resposta são gravados na mesma transação; o cliente consulta o histórico com seu token. O CLI não é um painel web autenticado: restrinja o arquivo SQLite e o terminal à conta do operador. Não coloque segredos nas respostas nem na linha de comando. Faça cópia consistente do banco antes de atualizar. A tabela de respostas é criada na primeira resposta, sem remover dados antigos. Voltar ao código anterior não remove a tabela; não use versões antigas para administrar chamados sem testar em cópia. Ainda não há publicação, TLS, autenticação administrativa web ou anexos.
