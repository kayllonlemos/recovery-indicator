# Recovery Indicator

Aplicativo local (Python + Tkinter + POO + SQLite) que estima **quando um grupo muscular pode receber um novo estímulo** a partir da fadiga percebida, e desenha o gráfico da janela de recuperação.

## Como usar
1. Escolha o grupo muscular, nível, séries, RIR, horas desde o treino e a fadiga percebida (0–10).
2. O gráfico e o resumo mudam em tempo real.
3. **Salvar no painel** registra a medição; a aba **Painel de grupos** mostra o status de cada músculo (pronto / faltam X h).
4. **Exportar gráfico (PNG)** gera a imagem para enviar ao aluno ou treinador.

## Instalar e abrir (sem executável)
Requisitos: **Python 3.10+** (python.org) com Tkinter (já vem no instalador oficial do Windows/macOS).

```bash
# 1) (recomendado) ambiente virtual
python -m venv .venv
.venv\Scripts\activate          # Windows (cmd)   |   source .venv/bin/activate  (Linux/macOS)

# 2) dependências e execução
python -m pip install -r requirements.txt
python main.py
```
Se faltar o matplotlib, o próprio `main.py` oferece instalar usando o mesmo Python que o executou. Testes: `python -m pip install -r requirements-dev.txt` e `python -m pytest`.

## Problemas comuns na instalação
| Sintoma | Causa provável | Solução |
|---|---|---|
| `'python'/'pip' não é reconhecido` | Python fora do PATH | Reinstale marcando *Add python.exe to PATH*, ou use `py -m pip ...` / `py main.py` |
| Abre a Microsoft Store ao digitar `python` | Atalho da Store | Configurações > Aplicativos > Aliases de execução: desative o `python.exe` |
| `No module named tkinter` / `_tkinter` | Python sem Tcl/Tk | Windows: rode o instalador > Modify > marque *tcl/tk and IDLE*. Ubuntu: `sudo apt install python3-tk`. macOS: `brew install python-tk` |
| `No module named matplotlib` mesmo após instalar | pip de outro Python | Sempre use `python -m pip install ...` (mesmo Python que roda o app) |
| `externally-managed-environment` (Linux) | Python do sistema protegido | Use o ambiente virtual acima |
| `Permission denied` / `WinError 5` | Sem permissão de escrita | Use o ambiente virtual ou `pip install --user` |
| `running scripts is disabled` ao ativar o venv (PowerShell) | ExecutionPolicy | `Set-ExecutionPolicy -Scope Process RemoteSigned` ou use o `cmd` |
| `SSL` / `ProxyError` / `timed out` | Rede, proxy ou certificado | `pip install matplotlib --trusted-host pypi.org --trusted-host files.pythonhosted.org`; configure o proxy se houver |
| `No matching distribution found` / `Failed building wheel` | Python muito novo/antigo ou 32 bits | Use Python 3.11/3.12 de 64 bits e `python -m pip install --upgrade pip` |
| Interface borrada no Windows | Escala de tela > 100% | Já tratado em `main.py`; se persistir, ajuste a compatibilidade de DPI do `python.exe` |

Erros inesperados em execução são gravados em `~/.recovery_indicator_erro.log`.

## Gráfico
- **x:** horas desde o treino (eixo superior em dias).
- **Azul:** síntese proteica elevada (janela anabólica). Quando cai a ~10% do pico, o estímulo daquela sessão acabou.
- **Laranja:** fadiga residual estimada, a partir da sua medição.
- **Verde:** janela ideal = quando a fadiga está ≤ 2/10 **e** a janela anabólica encerrou.

## Modelo
`MPS(t) = 100 · 0,10^(t / janela)` e `F(t) = F_agora · 0,5^((t − t_agora) / meia-vida)`.
Janela base (iniciante/intermediário/avançado): 56 / 44 / 36 h. Meia-vida da fadiga: 30 / 24 / 20 h.
Ambas são multiplicadas por fatores de grupo muscular, volume (séries), proximidade da falha (RIR) e sono/alimentação (ver `models.py` e `services.py`).

## Limitações (importante)
Os **valores base são heurísticas inspiradas na literatura, não fórmulas validadas em estudos**. A literatura mostra que a síntese proteica fica elevada por cerca de 24–48 h (um pouco mais em iniciantes), mas o tempo exato varia por pessoa, músculo e protocolo. A fadiga percebida também não mede hipertrofia diretamente. Use como guia e ajuste pelo desempenho real. Não substitui profissional de educação física ou saúde. Todas as constantes ficam em um só lugar para calibração.

## Referências para conferir
- Schoenfeld, Ogborn & Krieger (2016). Effects of resistance training frequency on measures of muscle hypertrophy. *Sports Medicine*.
- MacDougall et al. (1995). Time course for elevated muscle protein synthesis following heavy resistance exercise. *Can J Appl Physiol*.
- Phillips et al. (1997). Mixed muscle protein synthesis and breakdown after resistance exercise in humans. *Am J Physiol*.
- Damas et al. (2016). Resistance training-induced changes in integrated myofibrillar protein synthesis are related to hypertrophy only after attenuation of muscle damage. *J Physiol*.
- Schoenfeld & Contreras (2013). Is postexercise muscle soreness a valid indicator of muscular adaptations? *Strength Cond J*.
- Zourdos et al. (2016). Novel resistance training-specific RPE scale measuring repetitions in reserve. *J Strength Cond Res*.

## Estrutura
`main.py` · `fadiga_app/ambiente.py` (diagnóstico) · `models.py` (domínio) · `services.py` (cálculo) · `repository.py` (SQLite) · `grafico.py` (matplotlib) · `ui.py` (Tkinter) · `tests/`

Desenvolvido com apoio de LLMs.
