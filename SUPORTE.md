# Suporte técnico — rascunho 0.27

## Instalação e compatibilidade
Windows 10/11 x64: alvo, não validado. Windows 7 SP1: investigação, sem suporte confirmado; Python e PyInstaller modernos podem ser incompatíveis. RAM, CPU e disco mínimos ainda não medidos. Consulte README.md e scripts CMD. A distribuição portátil deve manter toda a pasta gerada. Não execute como administrador sem necessidade. NumPy é dependência; o build requer PyInstaller. A instalação atual pode precisar de internet; operação offline e distribuição offline ainda precisam de validação.

## Diagnóstico rápido
- Pacote inválido: preserve o ZIP original; confira manifesto e hashes com receive_bundle.py. Não altere a captura para forçar importação.
- Importação não concluída: confira taxa positiva, unidade, data ISO com fuso e formato CSV neutro. Corrija e repita. O teste de regressão 27 verifica que taxa zero não cria banco e que a tentativa seguinte válida grava um único registro.
- Banco inacessível: confirme caminho e permissões; não apague nem substitua o banco. Use backup.py conforme README e valide a cópia antes de qualquer intervenção.
- CSI não reconhecido: não instale drivers desconhecidos; registre modelo, versão e operação de exportação autorizada. O importador neutro não é decodificador CSI.

## Chamado
Registre versão, Windows, operação, mensagem de erro, passos de reprodução e impacto. Revise prints e logs para remover nomes de clientes, credenciais, caminhos privados e dados industriais. Não envie banco completo por padrão.

## Versões e rollback
0.27 é identificação de desenvolvimento, não versão estável. Preserve ZIP anterior e backup do banco. Teste atualizações em cópia; não abra banco de produção com versão anterior sem verificar compatibilidade de esquema. Migrações e rollback automatizado ainda pendentes.

## Diagnóstico exportável (0.28.0)
Na interface, selecione o banco e clique em Exportar diagnóstico; confirme e escolha um novo ZIP. Alternativa: `python diagnostics.py banco.sqlite diagnostico.zip`. O ZIP contém apenas diagnostico.json: versões Python/SQLite/aplicativo, família do sistema, resultado de quick_check e nomes de tabelas reconhecidas. Não inclui banco, medições, caminhos, nomes de clientes, mensagens de exceção ou logs brutos. Revise antes de enviar. Não sobrescreve arquivos. Banco ausente, inválido ou inacessível retorna unavailable; não cria banco. quick_check não equivale a auditoria de conteúdo, e pode demorar em bancos grandes. Execute auditoria separadamente. Não há upload automático.

### Recuperação não destrutiva (0.30)
Com o aplicativo fechado, execute `python backup.py backup.sqlite recuperado.sqlite` para validar e copiar um backup para um novo arquivo. Não sobrescreve o banco ativo. Abra a cópia separadamente e confira medições e históricos antes de qualquer troca manual. Requer sistema de arquivos com suporte a hard links (ex.: NTFS); não validado em Windows. Preserve o banco original. Não equivale a rollback de migração de esquema.

### Backup: falha ao publicar arquivo
O snapshot exige suporte a hard links no volume de destino (por exemplo NTFS; não presumir suporte em FAT/exFAT ou compartilhamentos). Se falhar, mantenha o banco original e tente outro destino local com suporte. Não substitua o banco em uso. O teste de falha simulada confirma limpeza do temporário e nova tentativa bem-sucedida em Linux; Windows ainda não testado.

### Migração experimental de banco de formas de onda (0.33.0)
Feche o programa e suspenda importações. Execute `python migration.py original.sqlite migrado.sqlite` em pasta com suporte a hard links (NTFS ou equivalente). A operação cria uma cópia consistente, acrescenta índice de histórico e marca `user_version=1`; não substitui o original. Valide auditoria e abra a cópia antes de utilizá-la. Em falha, continue com o original. Após novas gravações na cópia, voltar ao original pode perder essas gravações: preserve ambos e não faça substituição automática. Não se aplica a bancos exclusivamente escalares nem a bancos CSI proprietários. Windows ainda não validado.

### Migração opcional de histórico escalar (0.34.0)
Feche o programa e preserve o banco original. Em pasta local com suporte a hard links, execute `python -m scalar_migration antigo.sqlite novo.sqlite`. O destino deve ser inexistente. A cópia recebe índice de histórico e versão 1; inconsistências de auditoria bloqueiam a publicação. Registros legados sem auditoria permanecem identificados como tais, sem fabricar evidências. Bancos mistos com formas de onda são rejeitados. Confira os históricos antes de selecionar a nova cópia. Para rollback, volte a selecionar o original; alterações posteriores na cópia não são sincronizadas. Não apague o original. Windows ainda não validado.

### Integridade da distribuição (0.35.0)
A receita Windows gera SHA256SUMS.json na pasta portátil. Em ambiente Python confiável, execute `python release_manifest.py verify dist/MHM_Independente` antes de usar. Arquivos extras, ausentes ou alterados invalidam a verificação. O manifesto deve vir de uma fonte confiável independente: hashes não autenticam a origem nem substituem assinatura digital. Não atualize sobre a pasta anterior; mantenha versões em pastas separadas e preserve backups dos bancos. Windows 7 não é suportado pela receita Python 3.12; requer estudo separado. Build Windows ainda não executado.
