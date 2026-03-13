# Sistema Distribuído de Consulta de Nós Ativos Utilizando Sockets TCP em Python

## Gabriel Vaz Aires  
Curso de Engenharia de Software  
Disciplina: Sistemas Distribuídos  

---

# Resumo

Sistemas distribuídos são amplamente utilizados em aplicações modernas para permitir escalabilidade, tolerância a falhas e processamento distribuído entre múltiplos nós conectados em rede. Este trabalho apresenta a implementação de um sistema distribuído simples utilizando sockets TCP em Python, composto por um servidor central e múltiplos clientes que representam nós ativos no sistema. Cada cliente pode se registrar no servidor, enviar mensagens periódicas de heartbeat para indicar que permanece ativo, consultar a lista de nós conectados e realizar a desconexão quando necessário. O servidor mantém o estado dos nós em memória e utiliza um mecanismo de timeout para identificar nós inativos. O sistema foi implementado utilizando apenas bibliotecas padrão da linguagem Python, sem o uso de frameworks de rede ou protocolos de alto nível. Testes automatizados foram desenvolvidos para validar o funcionamento do sistema em diferentes cenários, incluindo concorrência, expiração de nós e tratamento de comandos inválidos. Os resultados demonstram que o sistema atende aos requisitos propostos e ilustra conceitos fundamentais de comunicação em sistemas distribuídos.

**Palavras-chave:** Sistemas Distribuídos, Sockets TCP, Comunicação Cliente-Servidor, Heartbeat, Python.

---

# 1. Introdução

Sistemas distribuídos são compostos por múltiplos processos ou computadores que trabalham em conjunto através de uma rede para executar tarefas de forma coordenada. Esse tipo de arquitetura é amplamente utilizado em aplicações modernas, incluindo serviços em nuvem, sistemas financeiros, aplicações web e infraestruturas de microserviços.

Uma das principais características de um sistema distribuído é a comunicação entre processos independentes. Essa comunicação geralmente ocorre por meio de troca de mensagens através da rede. Diversas tecnologias podem ser utilizadas para esse propósito, como HTTP, filas de mensagens ou protocolos especializados. Entretanto, a forma mais fundamental de comunicação em rede ocorre através de **sockets**, que permitem estabelecer conexões diretas entre processos.

Neste trabalho foi desenvolvido um sistema distribuído simples utilizando **Python 3** e comunicação via **sockets TCP**. O sistema consiste em um servidor central responsável por gerenciar o estado dos nós conectados e múltiplos clientes que representam nós distribuídos.

Cada cliente pode:

- registrar-se no servidor
- enviar mensagens periódicas de heartbeat
- consultar a lista de nós ativos
- desconectar-se do sistema

O objetivo principal é demonstrar na prática conceitos fundamentais de sistemas distribuídos, como comunicação cliente-servidor, concorrência no servidor, gerenciamento de estado distribuído e detecção de falhas.

---

# 2. Objetivos

## 2.1 Objetivo Geral

Desenvolver um sistema distribuído simples utilizando sockets TCP em Python para gerenciar e monitorar nós ativos em uma rede.

## 2.2 Objetivos Específicos

- Implementar comunicação cliente-servidor utilizando sockets TCP.
- Criar um protocolo textual simples para troca de mensagens entre processos.
- Permitir o registro de múltiplos nós distribuídos no servidor.
- Implementar um mecanismo de heartbeat para verificar se os nós continuam ativos.
- Permitir a consulta da lista de nós ativos.
- Implementar desconexão de nós do sistema.
- Implementar detecção automática de nós inativos por meio de timeout.
- Permitir concorrência no servidor através do uso de threads.

---

# 3. Fundamentação Teórica

## 3.1 Sistemas Distribuídos

Segundo Tanenbaum e Van Steen (2017), um sistema distribuído é definido como um conjunto de computadores independentes que aparece para os usuários como um sistema único e coerente. Esses sistemas são projetados para melhorar escalabilidade, disponibilidade e tolerância a falhas.

Em sistemas distribuídos, os componentes geralmente não compartilham memória e se comunicam exclusivamente por meio de troca de mensagens através da rede.

---

## 3.2 Comunicação Cliente-Servidor

O modelo cliente-servidor é uma arquitetura em que um processo servidor fornece serviços e múltiplos clientes fazem requisições a esse servidor. O servidor permanece escutando conexões em uma porta específica da rede, enquanto os clientes iniciam a comunicação.

Esse modelo é amplamente utilizado em diversas aplicações de rede, como servidores web, bancos de dados e sistemas de autenticação.

---

## 3.3 Sockets TCP

Sockets são uma interface de programação que permite comunicação entre processos através de uma rede. O protocolo TCP (Transmission Control Protocol) fornece uma comunicação confiável entre dois pontos.

Entre as principais características do TCP estão:

- comunicação orientada à conexão
- entrega confiável dos dados
- controle de erros
- garantia de ordem na entrega das mensagens

A linguagem Python oferece suporte nativo para sockets através da biblioteca padrão `socket`, permitindo a implementação de aplicações de rede sem dependência de bibliotecas externas.

---

## 3.4 Heartbeat em Sistemas Distribuídos

Heartbeat é um mecanismo utilizado para monitorar a disponibilidade de nós em um sistema distribuído. Nesse mecanismo, cada nó envia periodicamente uma mensagem ao servidor para indicar que continua ativo.

O servidor registra o horário do último heartbeat recebido. Caso um nó deixe de enviar heartbeats dentro de um intervalo definido, ele é considerado inativo ou desconectado.

Esse mecanismo é amplamente utilizado em clusters, sistemas de monitoramento e arquiteturas de alta disponibilidade.

---

## 3.5 Concorrência

Para permitir que múltiplos clientes se conectem simultaneamente ao servidor, foi utilizada concorrência baseada em threads. Cada nova conexão aceita pelo servidor é tratada em uma thread independente, permitindo que várias requisições sejam processadas ao mesmo tempo.

---

# 4. Arquitetura do Sistema

O sistema desenvolvido é composto por três componentes principais:

- servidor central
- clientes (nós distribuídos)
- sistema de testes automatizados

## Estrutura dos Arquivos
- server.py
- client.py
- test_system.py


## Funcionamento Geral

O funcionamento do sistema ocorre da seguinte forma:

1. O servidor inicia e abre um socket TCP para escutar conexões.
2. Clientes se conectam ao servidor.
3. Cada cliente registra um identificador único.
4. Clientes enviam heartbeats periódicos para indicar que permanecem ativos.
5. O servidor mantém uma lista de nós ativos em memória.
6. Clientes podem consultar a lista de nós conectados.
7. Clientes podem se desconectar do sistema.

---

# 5. Protocolo de Comunicação

Para a comunicação entre cliente e servidor foi definido um protocolo textual simples baseado em comandos.

Cada mensagem é delimitada por uma quebra de linha (`\n`).

## Comandos Enviados pelo Cliente

| Comando | Descrição |
|------|------|
| REGISTER:<node_id> | registra um nó |
| HEARTBEAT:<node_id> | envia heartbeat |
| LIST | solicita lista de nós ativos |
| QUIT:<node_id> | solicita desconexão |

---

## Respostas do Servidor

| Resposta | Significado |
|------|------|
| OK:REGISTERED | registro realizado com sucesso |
| OK:HEARTBEAT | heartbeat confirmado |
| NODES:id1,id2,id3 | lista de nós ativos |
| OK:BYE | desconexão confirmada |
| ERROR:UNKNOWN_COMMAND | comando inválido |

---

# 6. Implementação

## 6.1 Servidor

O servidor é responsável por:

- abrir o socket TCP
- aceitar conexões de clientes
- interpretar comandos recebidos
- armazenar os nós ativos em memória
- remover nós inativos

Os nós são armazenados em um dicionário Python contendo o identificador do nó, o timestamp do último heartbeat e o endereço da conexão.

```python
nodes = {
    node_id: {
        "last_seen": timestamp,
        "addr": (ip, port)
    }
}
```
Para evitar problemas de concorrência, o acesso a essa estrutura é protegido por um lock de sincronização.

## 6.2 Tratamento de Clientes
Cada cliente conectado é tratado por uma thread independente. Isso permite que múltiplos clientes interajam com o servidor simultaneamente.

- O fluxo de execução ocorre da seguinte forma:
- cliente conecta ao servidor
- servidor recebe a mensagem
- comando é interpretado
- resposta é enviada ao cliente

## 6.3 Expiração de Nós

O servidor considera um nó como inativo se ele permanecer mais de 10 segundos sem enviar heartbeat.

Uma thread de limpeza executa periodicamente e remove nós expirados da estrutura em memória.

## 6.4 Cliente

O cliente representa um nó distribuído que se conecta ao servidor.

Entre suas funcionalidades estão:

- conectar ao servidor
- registrar o nó
- enviar heartbeats periódicos
- consultar lista de nós ativos
- desconectar-se

O cliente possui também um modo interativo via terminal que permite executar comandos manualmente.

list
hb
quit
help

## 6.5 Heartbeat Automático

Para manter o nó ativo, o cliente executa uma thread que envia heartbeats automaticamente em intervalos regulares.

Esse mecanismo evita que o nó seja considerado inativo pelo servidor.

# 7. Testes Automatizados

Foi implementado um script de testes automatizados chamado test_system.py. Esse script executa diversos cenários para validar o funcionamento do sistema.

Os testes incluem:
- registro de nós
- envio de heartbeat
- tentativa de heartbeat sem registro
- consulta de nós ativos
- desconexão de nós
- expiração automática por timeout
- envio de comandos inválidos
- simulação de múltiplos clientes concorrentes

Esses testes garantem que o sistema funcione corretamente mesmo sob múltiplas conexões simultâneas.

# 8. Execução do Sistema
Iniciar o Servidor
python server.py

Iniciar um Cliente
python client.py --id node-A

Executar os Testes Automatizados
python test_system.py

# 9. Resultados

Durante os testes realizados, o sistema demonstrou funcionamento correto em todos os cenários testados.

Os principais resultados observados foram:

- registro correto de múltiplos nós
- atualização de estado através de heartbeats
- listagem correta de nós ativos
- remoção automática de nós inativos
- suporte a múltiplos clientes simultâneos
- tratamento adequado de comandos inválidos

Os testes automatizados confirmaram que o sistema atende aos requisitos definidos para o projeto.

# 10. Limitações do Sistema

Embora funcional, o sistema possui algumas limitações:

- armazenamento apenas em memória
- ausência de persistência em banco de dados
- protocolo textual simples
- ausência de autenticação de clientes
- comunicação sem criptografia

Essas limitações são aceitáveis para fins didáticos e acadêmicos.

11. Possíveis Melhorias

Entre possíveis melhorias futuras para o sistema estão:

- persistência em banco de dados
- autenticação de nós
- comunicação segura com TLS
- interface gráfica para monitoramento
- utilização de protocolos binários
- implementação de arquitetura peer-to-peer

# 12. Conclusão

Este trabalho apresentou o desenvolvimento de um sistema distribuído simples utilizando sockets TCP em Python. O sistema foi projetado para demonstrar conceitos fundamentais de comunicação em rede, gerenciamento de nós distribuídos, concorrência e detecção de falhas.

A aplicação permite que múltiplos clientes se registrem no servidor, enviem mensagens periódicas de heartbeat, consultem a lista de nós ativos e realizem desconexões controladas.

Além disso, foram desenvolvidos testes automatizados que validam o funcionamento do sistema em diferentes cenários, incluindo concorrência e falhas.

Os resultados demonstram que o sistema atende aos requisitos propostos e serve como uma base prática para o estudo de sistemas distribuídos e comunicação em rede.

Referências 

TANENBAUM, Andrew S.; VAN STEEN, Maarten. Distributed Systems: Principles and Paradigms. 2. ed. Pearson, 2017.

COULOURIS, George; DOLLIMORE, Jean; KINDBERG, Tim; BLAIR, Gordon. Distributed Systems: Concepts and Design. 5. ed. Addison-Wesley, 2012.

