# Formatos de arquivo aceitos

Todos são **CSV UTF-8** (com ou sem BOM), separados por **vírgula**, com **ponto decimal** e cabeçalho **exato**: mesmos nomes, mesma ordem, sem espaços.
As datas são ISO-8601 **com fuso** (`2026-11-25T12:00:00-03:00` ou `2026-11-25T15:00:00Z`).
Há exemplos sintéticos na raiz do repositório.

Nenhum destes formatos é nativo do CSI ou da Emerson. São formatos **neutros** do projeto.

## 1. Forma de onda: `amostra_sintetica.csv`
```
value
0.000000000000000000e+00
6.040118986384561683e-01
...
```
- Uma coluna, `value`, com uma amostra por linha e pelo menos 4 amostras finitas.
- Taxa, equipamento, ponto, unidade, data e origem **não** vêm no arquivo: são informados na tela, na linha de comando ou no manifesto.
- Amostragem uniforme. A taxa precisa ser conhecida.

## 2. Manifesto de lote: `manifesto_demo.csv`
```
file,asset,point,fs,unit,timestamp,synthetic
amostra_sintetica.csv,DEMO,H,1024,mm/s,2026-11-25T12:00:00-03:00,true
```
- `file`: caminho **relativo** a um CSV de forma de onda dentro da pasta do manifesto.
- `synthetic`: `true` ou `false`, em minúsculas.
- Cada linha é importada de forma independente. O resultado JSON informa `ok` ou `error` por linha.

## 3. Histórico escalar: `escalares_demo.csv`
```
asset,point,timestamp,unit,metric,value,synthetic
DEMO,H,2026-11-25T12:00:00-03:00,mm/s,rms,1.2,true
```
- `metric` aceita `rms`, `peak`, `peak_to_peak` e `overall_unspecified`.
- `value` precisa ser ≥ 0. `synthetic` aceita `true`/`false` (sem distinção de maiúsculas).
- O arquivo inteiro é validado antes de gravar: um erro cancela tudo.

## 4. Rota neutra: `rota_sintetica.csv`
```
sequence,asset,point,unit,sample_rate_hz,samples
1,DEMO,H,mm/s,1024,1024
2,DEMO,V,mm/s,1024,1024
```
- `sequence` começa em 1, sem lacunas nem repetições.
- `samples` ≥ 2, `sample_rate_hz` > 0.
- **Não enviar a rota ao CSI:** é um planejamento local.

## 5. Óleo: `oleo_sintetico.csv`
```
asset,point,timestamp,analyte,unit,value,synthetic
DEMO,REDUTOR,2026-11-01T00:00:00Z,Fe,ppm,10,true
```
- Limites: até 8 MiB e 50.000 linhas.
- `value` ≥ 0.
- Não pode haver duas amostras no mesmo instante para a mesma série.
- Só leitura: não grava no banco.

## 6. Pacote de captura (ZIP): `CAPTURA_SINTETICA_DEMO.zip`
```
manifest.json
exports/<arquivos exportados, bytes originais>
```
`manifest.json`:
```json
{
  "schema": 1,
  "metadata": {"origin": "synthetic|authorized_export", "device_model": "...",
               "software_version": "...", "export_operation": "...", "...": "..."},
  "files": [{"path": "exports/arquivo", "size_bytes": 123, "sha256": "<64 hex>"}],
  "note": "..."
}
```
- Gerado **somente** por `capture_bundle.py`, a partir do modelo `METADADOS_CSI_MODELO.json`.
- Verificado por `receive_bundle.py`, sem extrair. Limites: 2 GiB descompactados, 10.000 arquivos e manifesto de até 4 MiB.
- Rejeita:
  - `..`, nomes reservados do Windows e colisões de nome;
  - links simbólicos, entradas criptografadas e arquivos não declarados.

## 7. Saídas geradas
| Saída | Ferramenta | Observação |
|---|---|---|
| Espectro CSV (`frequency_hz,peak_amplitude`) | `mhm.py --spectrum` | Não sobrescreve: recusa nome existente antes de gravar no banco (P2-3 corrigido) |
| Histórico CSV | `history.py --output` | Não sobrescreve |
| Painel HTML | `dashboard.py` / botão **Abrir painel** | O painel da interface vai para a pasta temporária e **permanece lá** |
| Relatório HTML/JSON | `technical_report.py` / tela de Relatórios | Não sobrescreve |
| Rota JSON (`mhm-neutral-route-v1`) | `routes.py` | Não sobrescreve |
| Diagnóstico ZIP | `diagnostics.py` | Sem dados nem caminhos |
| Inventário JSON | `inspect_export.py`, `receive_bundle.py` | Revisar antes de compartilhar |
