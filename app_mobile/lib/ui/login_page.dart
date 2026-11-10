// Tela de login (View). Usuário e senha, como no frontend web do Sprint 1.
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../data/api.dart';
import '../state/sessao.dart';
import 'config_page.dart';

class LoginPage extends StatefulWidget {
  const LoginPage({super.key});

  @override
  State<LoginPage> createState() => _LoginPageState();
}

class _LoginPageState extends State<LoginPage> {
  final _usuario = TextEditingController();
  final _senha = TextEditingController();
  String? _erro;
  bool _enviando = false;

  @override
  void initState() {
    super.initState();
    final sessao = context.read<SessaoNotifier>();
    _usuario.text = sessao.usuario ?? '';
    if (sessao.expirada) {
      final n = sessao.pendentesAoExpirar;
      _erro = [
        'Sessão expirada. Faça login novamente.',
        if (sessao.operacaoRecusadaAoExpirar) 'A última operação não foi feita.',
        if (n > 0)
          '${n == 1 ? 'Sua operação pendente continua guardada' : 'Suas $n operações pendentes continuam guardadas'} '
              'neste aparelho e ${n == 1 ? 'será enviada' : 'serão enviadas'} sozinha${n == 1 ? '' : 's'} depois que você '
              'entrar. Não precisa refazer.',
      ].join(' ');
    }
  }

  @override
  void dispose() {
    _usuario.dispose();
    _senha.dispose();
    super.dispose();
  }

  Future<void> _entrar() async {
    if (_enviando) return; // Enter + toque não entram duas vezes
    setState(() {
      _enviando = true;
      _erro = null;
    });
    try {
      await context.read<SessaoNotifier>().entrar(_usuario.text, _senha.text);
    } on ApiErro catch (e) {
      if (mounted) setState(() => _erro = e.mensagem);
    } catch (e) {
      if (mounted) setState(() => _erro = 'Erro inesperado: $e');
    } finally {
      if (mounted) setState(() => _enviando = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('ICEIBank'),
        actions: [
          IconButton(
            tooltip: 'Configurações',
            icon: const Icon(Icons.settings),
            onPressed: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const ConfigPage())),
          ),
        ],
      ),
      body: Center(
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 420),
          child: ListView(
            shrinkWrap: true,
            padding: const EdgeInsets.all(24),
            children: [
              Text('Entrar', style: Theme.of(context).textTheme.headlineSmall),
              const SizedBox(height: 16),
              Semantics(
                identifier: 'login-usuario',
                child: TextField(
                  controller: _usuario,
                  decoration: const InputDecoration(labelText: 'Usuário'),
                  textInputAction: TextInputAction.next,
                ),
              ),
              const SizedBox(height: 8),
              Semantics(
                identifier: 'login-senha',
                child: TextField(
                  controller: _senha,
                  decoration: const InputDecoration(labelText: 'Senha'),
                  obscureText: true,
                  onSubmitted: (_) => _entrar(),
                ),
              ),
              const SizedBox(height: 16),
              Semantics(
                identifier: 'login-entrar',
                child: FilledButton(
                  onPressed: _enviando ? null : _entrar,
                  child: Text(_enviando ? 'Entrando...' : 'Entrar'),
                ),
              ),
              if (_erro != null) ...[
                const SizedBox(height: 12),
                Semantics(
                  identifier: 'login-erro',
                  liveRegion: true,
                  child: Text(_erro!, style: TextStyle(color: Theme.of(context).colorScheme.error)),
                ),
              ],
              const SizedBox(height: 16),
              Text('Usuários de teste: ana/senha-ana, bruno/senha-bruno, carla/senha-carla',
                  style: Theme.of(context).textTheme.bodySmall),
            ],
          ),
        ),
      ),
    );
  }
}
