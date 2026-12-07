# Entrega técnica — 07/12/2026

Base original desta entrega: MHM_C80_Recuperacao_Parcial_20261205.zip, SHA256 28f737a2aa82b41f53c3f8e577f17f5e7c9bb490b5576a3738eca9fe0281f9f2. Os 323 arquivos originais foram conferidos byte a byte e permanecem inalterados. BASELINE_SHA256.json contém hashes individuais. Esta entrega acrescenta documentação e utilitários de handoff, não altera o motor nem representa conclusão de C81.

Regressão nova: `PYTHONDONTWRITEBYTECODE=1 xvfb-run -a python -m pytest -q -p no:cacheprovider` — 604 passed, 95 subtests passed in 18.00s (Linux). Consulte TESTE_HANDOFF.log. Windows e CSI físico não homologados. ZIPs de C80 reconciliado (326 arquivos; SHA256 6b2dacfddf9ae5288542c1034696659f7843b19371d662aa1a42a9009dc0d27a) e C81 P12 não recuperados; buscar antes de promover linha principal. Não substituir versão mais nova.

## Execução local
Leia README.md e ESTADO_DO_PROJETO.md, que registram instruções por ciclo. Python 3.10+ e NumPy. No Windows, iniciar por instalar_windows.cmd e iniciar_windows.cmd; a receita não é uma homologação. Use apenas amostras sintéticas fornecidas para demonstração inicial. Teste em banco temporário. Para Claude: abrir terminal na raiz, iniciar `claude` e solicitar leitura de CLAUDE.md e HANDOFF.md antes de alterações.

## Publicação
O conector GitHub não disponibilizou criação de repositório nem transporte direto do ZIP do ambiente. O script publicar-github.ps1 cria `gabsmaco/mhm-independent` PRIVADO a partir desta pasta, após autenticação do GitHub CLI e verificação dos 323 hashes. Não usa outro repositório existente, nem solicita token manual. Execute em uma pasta recém-extraída sem alterações. Se o repositório já existir, o script aborta sem sobrescrever. Se criação ocorrer e push falhar, inspecione o estado e use `git push -u origin main` somente após conferir que o remoto é privado e corresponde à pasta.

Não inclua arquivos de clientes, código proprietário, credenciais, licenças ou arquivos de instalação de terceiros. A varredura de padrões de segredo realizada nesta entrega é limitada; o operador deve revisar antes de publicar. O ZIP contém documentação histórica, código independente, testes e amostras sintéticas; não contém DLLs nem bancos SQLite de cliente.

O script tambem cria a issue oficial de coordenacao depois de confirmar o repositorio privado. Leia COORDENACAO_IAS.md.
