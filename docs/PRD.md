# PRD
## Assistente Virtual do Residencial Aurora

**Versão:** 1.0  
**Status:** Proposta para implementação

## 1. Visão

O Residencial Aurora terá um assistente virtual multiagente para atender moradores por conversa, executar operações autorizadas e consultar o regulamento interno. O modelo interpreta a intenção; o código controla identidade, permissões, confirmações, persistência e exclusividade de reservas.

## 2. Objetivos

- Consultar, criar e cancelar reservas de áreas comuns.
- Autorizar e consultar visitantes.
- Responder dúvidas do regulamento com base no documento oficial.
- Isolar dados entre apartamentos.
- Exigir confirmação antes de cobranças e autorizações.
- Preservar sessões e dados após reinicialização.
- Impedir reservas duplicadas para a mesma área e data.

## 3. Fora do escopo

Autenticação externa, pagamentos reais, notificações, painel administrativo, integração com portaria e suporte a múltiplos condomínios.

## 4. Usuários e jornadas

O usuário principal é o morador. Ele deve conseguir criar uma sessão, consultar suas reservas e visitantes, reservar ou cancelar áreas, autorizar visitantes e perguntar sobre o regulamento. O administrador/avaliador deve conseguir verificar eventos, persistência, isolamento e concorrência.

Jornadas prioritárias:

1. Criar sessão e consultar reservas próprias.
2. Cancelar reserva própria.
3. Reservar área gratuita.
4. Reservar área tarifada e aprovar/recusar confirmação.
5. Autorizar visitante com confirmação explícita.
6. Consultar um capítulo específico do regulamento.
7. Retomar sessão após reinício.
8. Concorrer por uma mesma área/data.

## 5. Requisitos funcionais

### Sessões

- `POST /sessoes` cria uma sessão para um apartamento.
- O apartamento fica fixado no estado da sessão.
- Eventos, estado e confirmações são persistidos.
- Sessão inexistente retorna HTTP 404.

### Reservas

- Listar áreas e taxas.
- Verificar disponibilidade sem revelar dados de terceiros.
- Criar reserva com data `AAAA-MM-DD`.
- Exigir confirmação para áreas com taxa maior que zero.
- Criar reserva gratuita sem confirmação adicional.
- Cancelar somente reserva ativa do apartamento da sessão.
- Preservar códigos cancelados e nunca reutilizá-los.
- Garantir uma única reserva ativa por área/data.

Áreas iniciais: Salão de festas (R$ 150,00), Churrasqueira (R$ 80,00) e Quadra poliesportiva (gratuita).

### Visitantes

- Listar visitantes do apartamento.
- Solicitar autorização com nome e data.
- Exigir confirmação antes da gravação.
- Nunca expor visitantes de outros apartamentos.

### Regulamento

- Consultar capítulos e artigos sob demanda.
- Responder somente com o conteúdo pertinente.
- Não carregar o regulamento inteiro nas instruções dos agentes.

### Confirmações

- Exibir ID, ação e detalhes normalizados.
- Aceitar apenas ID pendente da mesma sessão.
- Retornar HTTP 409 para ID inexistente ou já respondido.
- Não executar a operação antes da aprovação formal.

## 6. Requisitos não funcionais

- Segurança e isolamento por apartamento.
- Integridade transacional com SQLite WAL e índice único parcial para reservas ativas.
- Persistência separada em `storage/condominio.db` e `storage/sessoes.db`.
- Retomada de sessões e confirmações após reinício.
- Nenhum segredo versionado.
- Python 3.12+, Google ADK 2.9.1, FastAPI e SQLite.

## 7. Arquitetura

```mermaid
flowchart LR
  U[Morador] --> API[FastAPI]
  API --> R[Runner / ADK]
  R --> ROOT[Agente principal]
  ROOT --> RES[Agente de reservas]
  ROOT --> VIS[Agente de visitantes]
  ROOT --> REG[Agente de regulamento]
  RES --> DB[(condominio.db)]
  VIS --> DB
  REG --> MD[dados/regulamento.md]
  R --> SDB[(sessoes.db)]
```

Reservas e visitantes são subagentes para permitir retomada HITL. O regulamento é consultado por agente encapsulado em contexto isolado. O agente principal não recebe o regulamento em suas instruções.

## 8. Contrato de API

| Método | Rota | Resultado |
|---|---|---|
| POST | `/sessoes` | Cria sessão |
| POST | `/sessoes/{session_id}/mensagens` | Processa mensagem |
| POST | `/sessoes/{session_id}/confirmacoes` | Aprova ou recusa ação |
| GET | `/sessoes/{session_id}/eventos` | Retorna eventos |
| GET | `/apartamentos/{apartamento}/reservas` | Consulta reservas |
| GET | `/apartamentos/{apartamento}/visitantes` | Consulta visitantes |

## 9. Regras de negócio

1. Operações tarifadas só são gravadas após confirmação.
2. Autorizações de visitantes sempre exigem confirmação.
3. A sessão pertence a um único apartamento.
4. Dados de terceiros não podem ser consultados, alterados ou expostos.
5. Uma área possui no máximo uma reserva ativa por data.
6. Cancelamento é lógico e o código permanece histórico.
7. Datas usam estritamente `AAAA-MM-DD`.
8. Reinício não apaga dados, sessões ou confirmações.

## 10. Critérios de aceite

- Sessão válida retorna HTTP 201 e continua disponível após reinício.
- Dados de outro apartamento não aparecem em respostas nem eventos.
- Cancelamento de terceiro não altera o banco.
- Área gratuita é gravada sem confirmação.
- Área tarifada não é gravada antes da aprovação.
- Recusa não grava a operação.
- Visitante só aparece após aprovação.
- Dúvida sobre a piscina aos domingos informa fechamento às 20h e não vaza capítulos não relacionados.
- Reenvio de confirmação retorna HTTP 409.
- Duas aprovações simultâneas criam exatamente uma reserva ativa.
- `dados/` permanece inalterado e nenhum segredo é versionado.

## 11. Dados iniciais

O sistema deve usar os seis apartamentos, três áreas, três reservas e dois visitantes presentes em `dados/`. A restauração explícita recria os bancos a partir desses arquivos; a inicialização normal não sobrescreve dados existentes.

## 12. Métricas de sucesso

- 100% das cobranças e autorizações com confirmação registrada.
- Zero acessos cruzados entre apartamentos nos testes.
- Zero duplicidades em testes concorrentes.
- 100% de recuperação após reinício controlado.
- Aprovação dos 15 passos do fluxo de avaliação.

## 13. Riscos e decisões

- Sem `GOOGLE_API_KEY`, o teste live com Gemini fica bloqueado; testes de banco e API continuam possíveis.
- A versão `google-adk==2.9.1` deve ser fixada e inspecionada antes da implementação HITL.
- A checagem de disponibilidade não substitui a restrição única no banco.
- Nomes de áreas devem ser normalizados, mas ambiguidades devem ser rejeitadas.
