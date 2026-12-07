# Runbook de suporte e operação

Para quem atende o cliente (nível 1) e para quem investiga a fundo (nível 2: DBA ou desenvolvedor). Não é preciso conhecer a regra de negócio de vibração para seguir os procedimentos.
Complementa o `SUPORTE.md` (rascunho 0.27–0.35), que continua válido.

## 0. Regras de ouro do atendimento
1. **Preserve primeiro, investigue depois.** Antes de qualquer coisa, peça ao cliente que **feche o programa** e faça backup (§3.1). Nunca trabalhe no banco original.
2. **Nada de apagar, substituir ou "consertar" à mão** banco, ZIP de captura ou arquivo exportado.
3. **Privacidade (LGPD):**
   - Peça só o **diagnóstico** (§3.4), que não traz dados.
   - Banco completo só com **autorização por escrito** do cliente, por canal seguro, e apagado ao final.
   - Nunca envie dados de cliente ao GitHub nem a chats de IA.
4. **Não prometa** compatibilidade com o CSI ou com o software da Emerson. A resposta padrão é: "O protótipo importa CSV neutro; leitura direta do coletor está em estudo".

## 1. Triagem (checklist do nível 1)

Registre no chamado (portal ou planilha):

| Campo | Como obter |
|---|---|
| Versão do aplicativo | Barra de título da central, ou `diagnostico.json` → `version` (hoje `0.80.0`) |
| Windows (versão e edição) e se é 64 bits | `winver` |
| Instalação | Portátil (pasta `MHM_Central`), `.venv` (scripts `.cmd`) ou Linux |
| Onde está o banco | Campo **Banco SQLite** na tela. Anotar só o tipo de disco (local, pendrive, rede), **não o caminho completo** |
| Operação que falhou | Ex.: "Importar medição", "Criar backup" |
| Mensagem exata | Print da janela de erro, revisado para não mostrar nomes de clientes |
| Reproduz de novo? | Sim/Não, e passos |
| Impacto | Bloqueia o trabalho? Perdeu dados? |

Depois procure a mensagem na tabela da §4. Se não estiver lá, ou se o estado de auditoria for `mismatch`/`orphan`, **escale para o nível 2** (§5).

## 2. Saúde do ambiente (5 minutos)

**Windows (instalação `.venv`):**
```bat
cd C:\caminho\mhm-independent
.venv\Scripts\python.exe --version
.venv\Scripts\python.exe -c "import numpy, tkinter, sqlite3; print(numpy.__version__, tkinter.TkVersion, sqlite3.sqlite_version)"
.venv\Scripts\python.exe -m unittest discover -q
```
O esperado é `Ran 604 tests … OK`. Se algum teste falhar, o problema é de **ambiente** (Python, NumPy ou Tk), não do banco do cliente.

**Distribuição portátil:**
```bat
python release_manifest.py verify dist\MHM_Central
```
Se houver arquivo extra, faltando ou alterado, **reinstale a pasta inteira** a partir do pacote original. Não copie arquivos soltos.

## 3. Procedimentos

### 3.1 Backup (sempre antes de qualquer intervenção)
1. Feche o programa, a central e qualquer janela que use o banco.
2. Na interface, clique em **Criar backup** e escolha um **nome novo**. Pela linha de comando:
   ```bat
   python backup.py C:\dados\mhm.sqlite C:\dados\backup_2026-12-07.sqlite
   ```
3. Confirme que o arquivo novo existe e tem tamanho parecido com o do original.

| Falhou com | Causa | Ação |
|---|---|---|
| `FileExistsError` / "File exists" | O destino já existe | Escolher outro nome |
| `Banco sem tabela requerida` | O banco só tem escalares (P1-3) | Contorno temporário: com o programa fechado, copiar o arquivo `.sqlite` pelo Explorer. Registrar o chamado |
| Erro de link / "Função incorreta" / `OSError` no `link` | O destino é FAT/exFAT (pendrive) ou um compartilhamento | Salvar em disco local NTFS e depois copiar para o pendrive |
| `Backup inconsistente` | O original está corrompido | **Escalar para o nível 2.** Não tentar de novo por cima |

### 3.2 Restaurar a partir de um backup
O sistema **não** substitui o banco em uso. A restauração é feita por **seleção**, não por cópia por cima:
1. Valide o backup num arquivo novo: `python backup.py backup.sqlite restaurado.sqlite`.
2. Rode a auditoria: `python audit.py restaurado.sqlite`. O esperado é só `ok` ou `legacy_untracked`.
3. Na interface, em **Banco SQLite**, selecione `restaurado.sqlite`.
4. Confira as medições e as tendências antes de usar.
5. **Guarde o original danificado** (renomeie para `*_ORIGINAL_NAO_APAGAR.sqlite`). Ele pode ser necessário para análise.

### 3.3 Verificar integridade
- **Conteúdo** (hash das medições): botão **Verificar auditoria** ou `python audit.py banco.sqlite`. A interpretação dos estados está em `docs/BANCO_DE_DADOS.md` §4.
- **Física** (estrutura do SQLite): faça numa **cópia** e rode `PRAGMA integrity_check;` (ver `docs/BANCO_DE_DADOS.md` §3).

### 3.4 Diagnóstico para o suporte (o que pedir ao cliente)
Botão **Exportar diagnóstico**, ou `python diagnostics.py banco.sqlite diagnostico.zip`.
O ZIP traz só `diagnostico.json`, com versão do app, Python, SQLite, sistema, resultado do `quick_check` e tabelas reconhecidas.
- `database.status`:
  - `ok`: integridade física ok.
  - `integrity_error`: **escalar**.
  - `unavailable`: caminho errado, sem permissão ou arquivo que não é SQLite.
- Limitação conhecida: a tabela de rotas (`neutral_routes`) **não aparece** em `recognized_tables`, porque o diagnóstico procura por nomes antigos (`routes`, `route_points`). Isso não indica erro.

### 3.5 Importação recusada
Toda importação recusada **não grava nada**: dá para corrigir o arquivo e tentar de novo. Confira:
- O CSV tem **exatamente** o cabeçalho esperado (ver `docs/FORMATOS_DE_ARQUIVO.md`).
- A taxa é um número maior que zero.
- A data é ISO **com fuso**: `2026-11-25T12:00:00-03:00` ou `…Z`.
- A marcação de origem (sintético ou real) está correta. Ela não pode ser trocada depois.

**Reimportar o mesmo arquivo** com os mesmos dados não duplica. Mas o mesmo arquivo com a data escrita em **outro fuso cria duplicata** (P1-1). Use sempre o mesmo formato de data.

### 3.6 Migração de esquema
Só faça quando o desenvolvimento pedir e sempre gerando **arquivo novo**:
```bat
python migration.py mhm.sqlite mhm_v1.sqlite
```
Se o banco tiver escalares **e** formas de onda, a migração escalar recusa ("Banco misto") e só a de forma de onda roda (P1-2). Registre o chamado em vez de insistir.

### 3.7 Portal de suporte (operador)
```bash
python -m portal.web --db tickets.sqlite            # só na própria máquina, http://127.0.0.1:8765/
python -m portal.admin --db tickets.sqlite list
python -m portal.admin --db tickets.sqlite respond PROTOCOLO atendimento "Em análise"
```
- Não exponha a porta na rede.
- Token perdido não se recupera: abra um novo chamado.
- Faça backup do `tickets.sqlite` com o portal parado:
  ```bash
  python -c "from backup import snapshot; print(snapshot('tickets.sqlite','tickets_backup.sqlite',required_table='tickets'))"
  ```

## 4. Mensagens de erro: causa e ação

| Mensagem (ou trecho) | Onde | Causa provável | Ação |
|---|---|---|---|
| `CSV neutro exige coluna value` | Importar medição | A 1ª linha não é exatamente `value` | Corrigir o cabeçalho (sem espaços, sem outras colunas) |
| `Linha N: forma de onda invalida` | Importar medição | Linha vazia, coluna a mais **ou vírgula decimal** (`1,5` vira duas colunas) | Corrigir a linha N; usar ponto decimal (`1.5`) |
| `could not convert string to float` | Importar | Texto no lugar de número (ex.: `abc`, `1.5mm`) | Deixar só números |
| `Sinal ou taxa invalida` | Importar | Menos de 4 amostras, NaN/infinito ou taxa ≤ 0 | Conferir o arquivo e a taxa |
| `Sinal ou taxa fora da faixa numerica suportada` / `Resultado numerico invalido` | Importar | Valores extremos | Conferir a unidade e a escala do arquivo |
| `Metadados obrigatorios` | Importar | Equipamento, ponto ou unidade em branco | Preencher |
| `Timestamp precisa de fuso horario` | Importar e histórico | Data sem `-03:00` ou `Z` | Acrescentar o fuso |
| `Invalid isoformat string` | Importar | Data em formato não ISO (ex.: `25/11/2026`) | Usar `2026-11-25T12:00:00-03:00` |
| `Cabeçalho inválido: file,asset,…` | Lote | O manifesto não tem as 7 colunas na ordem | Ver `FORMATOS_DE_ARQUIVO.md` §2 |
| `Arquivo fora da pasta do manifesto` | Lote | Caminho absoluto ou `..` | Colocar os CSV na pasta do manifesto |
| `synthetic exige true ou false` | Lote | Valor diferente de `true`/`false` (minúsculas) | Corrigir |
| `Cabecalho neutro invalido` | Escalares | Cabeçalho diferente de `asset,point,timestamp,unit,metric,value,synthetic` | Corrigir |
| `Linha N: valor, origem ou metrica invalida` | Escalares | Valor negativo, métrica fora da lista ou `synthetic` inválido | Corrigir a linha N |
| `Arquivo vazio` | Escalares | Só tem o cabeçalho | Conferir a exportação |
| `Sequência deve ser contínua, única e iniciar em 1` | Rota | Sequência com lacuna ou repetida | Renumerar 1, 2, 3… |
| `Manifesto ausente`, `Arquivos não declarados`, `Integridade divergente`, `Arquivo ausente ou tamanho divergente` | Receber ZIP | Pacote incompleto ou alterado depois de criado | **Não editar o ZIP.** Pedir um pacote novo gerado por `capture_bundle.py` |
| `Caminho incompatível com Windows`, `Colisão de nomes portáveis` | Captura ou ZIP | Nomes reservados (`CON`, `AUX`…) ou nomes iguais ignorando maiúsculas | Renomear **a cópia** da exportação, nunca o original |
| `Origem divergente do pacote` | Importar do ZIP | A coluna `synthetic` do CSV contradiz a origem do pacote | Corrigir a origem na captura |
| `Formato neutro não reconhecido` / `Forma de onda neutra não reconhecida` | Importar do ZIP | O arquivo dentro do ZIP não é CSV neutro (provavelmente formato do CSI) | Esperado: o formato do CSI ainda não é suportado |
| `Banco sem medições` | Auditoria | O banco não tem forma de onda | Normal se só tiver escalares |
| `Banco sem tabela requerida` | Backup | Ver §3.1 | — |
| `Banco misto: migracao separada requerida` | Migração escalar | Ver §3.6 | — |
| `Versao de esquema desconhecida` | Migração | Banco criado por versão mais nova | **Não usar versão antiga com banco novo.** Atualizar o aplicativo |
| `Integridade da medição divergente` / `Métricas armazenadas divergentes` | Relatório | Hash ou métricas alterados fora do aplicativo | **Escalar** (possível adulteração ou corrupção) |
| `Série vazia ou limite de registros excedido` | Relatório | Nenhuma medição, ou mais de 1.000 na série | Escolher outra série. O limite é do protótipo |
| `Nao misture dados reais e sinteticos` | Tendência | Seleção com as duas origens | Filtrar uma origem |
| `database is locked` | Qualquer | Outro processo gravando (outra janela, antivírus, sincronizador de nuvem) | Fechar as outras janelas e tirar o banco de pastas OneDrive/Dropbox |
| `unable to open database file` | Qualquer | Caminho inexistente ou sem permissão | Conferir a pasta e as permissões. Não rodar como administrador |
| `File exists` / `FileExistsError` | Exportações | O sistema não sobrescreve | Escolher um nome novo |

## 5. Escalonamento para o nível 2

Escalar quando houver:
- auditoria com `mismatch` ou `orphan`;
- `integrity_error` ou `Backup inconsistente`;
- divergência de métricas no relatório;
- perda aparente de dados;
- erro não listado na §4.

Pacote de escalonamento:
1. `diagnostico.zip`.
2. Saída de `python audit.py` (JSON). Contém só IDs e estados.
3. Passos de reprodução e prints revisados.
4. **Somente com autorização:** uma cópia do banco, criptografada (ex.: ZIP com senha AES) e enviada por canal seguro. Registrar quem recebeu e quando apagar.

Nível 2 (DBA ou desenvolvedor):
1. Trabalhar **somente em cópia**.
2. Rodar as consultas de `docs/BANCO_DE_DADOS.md` §3.
3. Reproduzir com dados sintéticos e criar um **teste automatizado** que falhe.
4. Corrigir via PR (ver `docs/CONTRIBUINDO.md`).
5. Entregar ao cliente **um arquivo novo** e as instruções de seleção (§3.2). Nunca editar o banco do cliente diretamente.

## 6. Atualização de versão para clientes
1. Backup do banco (§3.1).
2. Instalar a nova versão numa **pasta nova**. Não sobrescrever a anterior.
3. `release_manifest.py verify` na pasta nova.
4. Abrir **uma cópia** do banco na versão nova e conferir.
5. Manter a versão anterior e o backup até o cliente confirmar que está tudo certo.
6. **Nunca** abrir um banco migrado com uma versão anterior.
