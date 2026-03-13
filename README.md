# Sistema Distribuído com Sockets TCP em Python

> **Artigo Técnico Disponível:** [Leia o artigo completo sobre os fundamentos deste sistema](artigo.md).  
> **Autor:** Gabriel Aires

Sistema de consulta de nós ativos implementado com **sockets TCP puros** e apenas
bibliotecas padrão do Python 3.

---

## Arquitetura

```
┌─────────────────────────────────────────────────────────┐
│                     server.py                           │
│                                                         │
│  ┌──────────────┐   ┌────────────────────────────────┐  │
│  │  TCP Socket  │   │     nodes: dict (em memória)   │  │
│  │  0.0.0.0:9000│   │  { node_id: {last_seen, addr} }│  │
│  └──────┬───────┘   └────────────────────────────────┘  │
│         │  accept()          ↑ nodes_lock (RLock)        │
│  ┌──────▼───────────────┐   ┌──────────────────────┐    │
│  │  Thread por cliente  │   │  Daemon cleanup thread│    │
│  │  handle_client()     │   │  (expira nós a cada 5s│    │
│  └──────────────────────┘   └──────────────────────┘    │
└─────────────────────────────────────────────────────────┘
         ▲              ▲              ▲
         │              │              │
   client.py       client.py      client.py
   (node-A)        (node-B)       (node-C)
```

### Componentes

| Arquivo         | Papel                                            |
|-----------------|--------------------------------------------------|
| `server.py`     | Servidor central multi-threaded                  |
| `client.py`     | Nó cliente com heartbeat automático e CLI        |
| `test_system.py`| Suite de testes automatizados (8 cenários)       |

---

## Protocolo de Comunicação

Protocolo **textual simples**, mensagens delimitadas por `\n` (newline).

### Cliente → Servidor

| Mensagem              | Descrição                          |
|-----------------------|------------------------------------|
| `REGISTER:<node_id>`  | Registra o nó no servidor          |
| `HEARTBEAT:<node_id>` | Atualiza o timestamp do nó         |
| `LIST`                | Solicita lista de nós ativos       |
| `QUIT:<node_id>`      | Remove o nó e encerra a conexão    |

### Servidor → Cliente

| Resposta                     | Significado                        |
|------------------------------|------------------------------------|
| `OK:REGISTERED`              | Registro confirmado                |
| `OK:HEARTBEAT`               | Heartbeat recebido                 |
| `NODES:node1,node2,node3`    | Lista de nós ativos separados por `,` |
| `NODES:`                     | Nenhum nó ativo                    |
| `OK:BYE`                     | Desconexão confirmada              |
| `ERROR:NOT_REGISTERED`       | HEARTBEAT para nó inexistente      |
| `ERROR:MISSING_NODE_ID`      | Campo node_id ausente              |
| `ERROR:UNKNOWN_COMMAND`      | Comando não reconhecido            |

### Exemplo de sessão

```
Cliente                          Servidor
──────                           ────────
REGISTER:node-A          →
                         ←       OK:REGISTERED
HEARTBEAT:node-A         →
                         ←       OK:HEARTBEAT
LIST                     →
                         ←       NODES:node-A,node-B
QUIT:node-A              →
                         ←       OK:BYE
[socket fechado]
```

---

## Como executar

### Pré-requisitos

- Python 3.10 ou superior
- Nenhuma dependência externa

### 1. Iniciar o servidor

```bash
python server.py
```

Saída esperada:
```
10:00:00 [SERVER] INFO Servidor escutando em 0.0.0.0:9000
10:00:00 [SERVER] INFO Timeout de nós: 10s | Limpeza a cada: 5s
```

### 2. Conectar clientes (terminais separados)

```bash
# Terminal 2
python client.py --id node-A

# Terminal 3
python client.py --id node-B --heartbeat 3

# Servidor remoto
python client.py --id node-C --host 192.168.1.100 --port 9000
```

Opções disponíveis:

```
--id          node_id único (obrigatório)
--host        endereço do servidor    (padrão: 127.0.0.1)
--port        porta do servidor       (padrão: 9000)
--heartbeat   intervalo em segundos   (padrão: 5)
--no-auto-heartbeat   desativa heartbeat automático
```

### 3. Comandos interativos do cliente

```
[node-A] > list    # lista nós ativos
[node-A] > hb      # envia heartbeat manual
[node-A] > quit    # desconecta e encerra
[node-A] > help    # exibe ajuda
```

### 4. Executar testes automatizados

Com o servidor **rodando**, em outro terminal:

```bash
python test_system.py
```

Saída esperada:
```
=======================================================
  TESTES DO SISTEMA DISTRIBUÍDO DE NÓS ATIVOS
=======================================================
  Servidor: 127.0.0.1:9000

── Teste 1: Registro básico ──────────────────────────
  ✓ PASS  registro confirmado

── Teste 2: Heartbeat ────────────────────────────────
  ✓ PASS  heartbeat confirmado
...
=======================================================
  Resultado: 8/8 testes passaram — TUDO OK!
=======================================================
```

> ⚠️ O Teste 6 (expiração) aguarda ~12 segundos intencionalmente.

---

## Decisões de Design

### Concorrência no servidor

Cada cliente aceito pelo `server.accept()` recebe uma **thread dedicada**
(`handle_client`). O acesso ao dicionário `nodes` é protegido por um
`threading.Lock`, garantindo consistência sem race conditions.

### Expiração de nós

Uma **thread daemon** (`cleanup_expired_nodes`) acorda a cada `CLEANUP_INTERVAL`
segundos e remove nós cujo `last_seen` está além de `NODE_TIMEOUT`. Isso mantém
a estrutura limpa e o `LIST` sempre preciso, sem verificação inline.

### Robustez

- `SO_REUSEADDR` evita "address already in use" ao reiniciar o servidor.
- `try/except` em `handle_client` captura `ConnectionResetError` e
  `BrokenPipeError` (cliente que cai sem enviar QUIT).
- `send_recv` no cliente usa um loop de leitura até encontrar `\n`, evitando
  leituras parciais em mensagens grandes.

### Serialização

Optou-se por protocolo **textual** (strings UTF-8 terminadas em `\n`) em vez
de JSON ou pickle, por ser mais simples de depurar com `netcat` ou `telnet` e
suficiente para a carga de mensagens do sistema.

---

## Constantes configuráveis

| Constante          | Arquivo     | Valor padrão | Descrição                       |
|--------------------|-------------|-------------|----------------------------------|
| `NODE_TIMEOUT`     | server.py   | `10`        | Segundos para expirar nó         |
| `CLEANUP_INTERVAL` | server.py   | `5`         | Intervalo da varredura           |
| `PORT`             | server.py   | `9000`      | Porta de escuta                  |
| `DEFAULT_HB_SECS`  | client.py   | `5`         | Intervalo de heartbeat padrão    |
