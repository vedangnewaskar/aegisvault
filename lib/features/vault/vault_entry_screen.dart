import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../theme/app_theme.dart';
import '../../core/network/api_client.dart';
import 'vault_api.dart';

class VaultEntryScreen extends ConsumerStatefulWidget {
  const VaultEntryScreen({super.key});

  @override
  ConsumerState<VaultEntryScreen> createState() => _VaultEntryScreenState();
}

class _VaultEntryScreenState extends ConsumerState<VaultEntryScreen> {
  bool _lockingPreviousSession = false;
  bool _previousSessionLockFailed = false;

  @override
  Widget build(BuildContext context) {
    final ref = this.ref;
    final status = ref.watch(vaultStatusProvider);

    return Scaffold(
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(24),
          child: Center(
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 560),
              child: status.when(
                loading: () => const _LoadingCard(),
                error: (error, _) => _ErrorCard(
                  message: _friendlyError(error),
                  onRetry: () => ref.invalidate(vaultStatusProvider),
                ),
                data: (value) {
                  if (_previousSessionLockFailed) {
                    return _ErrorCard(
                      message: 'The previous vault session could not be locked. Check the backend and try again.',
                      onRetry: () {
                        setState(() => _previousSessionLockFailed = false);
                        ref.invalidate(vaultStatusProvider);
                      },
                    );
                  }

                  if (value['unlocked'] == true && !_lockingPreviousSession) {
                    _lockingPreviousSession = true;

                    WidgetsBinding.instance.addPostFrameCallback((_) async {
                      try {
                        await ref.read(vaultApiProvider).lock();

                        if (mounted) {
                          ref.read(vaultSessionProvider.notifier).markLocked();
                          ref.invalidate(vaultStatusProvider);
                          setState(() => _lockingPreviousSession = false);
                        }
                      } catch (_) {
                        if (mounted) {
                          setState(() {
                            _lockingPreviousSession = false;
                            _previousSessionLockFailed = true;
                          });
                        }
                      }
                    });

                    return const _LoadingCard();
                  }

                  if (value['initialized'] != true) {
                    return const _SetupScreen();
                  }

                  if (value['recovery_key_confirmed'] != true ||
                      value['database_initialized'] != true) {
                    return const _ResumeSetupScreen();
                  }

                  return const _UnlockScreen();
                },
              ),
            ),
          ),
        ),
      ),
    );
  }
}

class _LoadingCard extends StatelessWidget {
  const _LoadingCard();

  @override
  Widget build(BuildContext context) => const _BrandCard(
    child: Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        Icon(Icons.shield_rounded, color: AppColors.primary, size: 34),
        SizedBox(height: 12),
        Text(
          'AEGISVAULT',
          style: TextStyle(fontWeight: FontWeight.bold, letterSpacing: 1.2),
        ),
        SizedBox(height: 18),
        CircularProgressIndicator(),
      ],
    ),
  );
}

class _ErrorCard extends StatelessWidget {
  const _ErrorCard({required this.message, required this.onRetry});

  final String message;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) => _BrandCard(
    child: Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        const Icon(Icons.cloud_off_rounded, color: AppColors.warning, size: 34),
        const SizedBox(height: 16),
        const Text(
          'Vault unavailable',
          style: TextStyle(fontSize: 22, fontWeight: FontWeight.bold),
        ),
        const SizedBox(height: 8),
        Text(
          message,
          textAlign: TextAlign.center,
          style: const TextStyle(color: AppColors.textSecondary),
        ),
        const SizedBox(height: 22),
        ElevatedButton(onPressed: onRetry, child: const Text('Try again')),
      ],
    ),
  );
}

class _SetupScreen extends StatefulWidget {
  const _SetupScreen();

  @override
  State<_SetupScreen> createState() => _SetupScreenState();
}

class _SetupScreenState extends State<_SetupScreen> {
  final _formKey = GlobalKey<FormState>();
  final _password = TextEditingController();
  final _confirmation = TextEditingController();

  bool _busy = false;
  String? _error;

  @override
  void dispose() {
    _password.dispose();
    _confirmation.dispose();
    super.dispose();
  }

  Future<void> _create() async {
    if (!_formKey.currentState!.validate()) return;

    setState(() {
      _busy = true;
      _error = null;
    });

    try {
      final result = await ProviderScope.containerOf(context)
          .read(vaultApiProvider)
          .initialize(_password.text);

      if (!mounted) return;

      await Navigator.of(context).push<void>(
        MaterialPageRoute(
          builder: (_) => _RecoveryScreen(
            recoveryKey: result['recovery_key'] as String,
            password: _password.text,
          ),
        ),
      );

      if (mounted) {
        ProviderScope.containerOf(context).invalidate(vaultStatusProvider);
      }
    } catch (error) {
      if (mounted) {
        setState(() => _error = _friendlyError(error));
      }
    } finally {
      if (mounted) {
        setState(() => _busy = false);
      }
    }
  }

  @override
  Widget build(BuildContext context) => _BrandCard(
    child: Form(
      key: _formKey,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        mainAxisSize: MainAxisSize.min,
        children: [
          const _BrandHeader(
            eyebrow: 'PRIVATE BY DESIGN',
            title: 'Create your vault',
            subtitle: 'Set a strong password to protect your encrypted financial data.',
          ),
          const SizedBox(height: 28),
          _PasswordField(controller: _password, label: 'Vault password'),
          const SizedBox(height: 14),
          _PasswordField(
            controller: _confirmation,
            label: 'Confirm password',
            validator: (value) =>
                value != _password.text ? 'Passwords do not match.' : null,
          ),
          if (_error != null) _InlineError(_error!),
          const SizedBox(height: 22),
          ElevatedButton(
            onPressed: _busy ? null : _create,
            child: _busy
                ? const SizedBox(
                    height: 18,
                    width: 18,
                    child: CircularProgressIndicator(strokeWidth: 2),
                  )
                : const Text('Create secure vault'),
          ),
          const SizedBox(height: 16),
          const Text(
            'Your password is used to unlock the encrypted vault and is never stored by this app.',
            textAlign: TextAlign.center,
            style: TextStyle(
              color: AppColors.textSecondary,
              fontSize: 12,
              height: 1.5,
            ),
          ),
        ],
      ),
    ),
  );
}

class _RecoveryScreen extends StatefulWidget {
  const _RecoveryScreen({required this.recoveryKey, required this.password});

  final String recoveryKey;
  final String password;

  @override
  State<_RecoveryScreen> createState() => _RecoveryScreenState();
}

class _RecoveryScreenState extends State<_RecoveryScreen> {
  final _confirmation = TextEditingController();

  bool _saved = false;
  bool _busy = false;
  String? _error;

  @override
  void dispose() {
    _confirmation.dispose();
    super.dispose();
  }

  Future<void> _confirm() async {
    if (!_saved || _confirmation.text.trim().isEmpty) return;

    setState(() {
      _busy = true;
      _error = null;
    });

    try {
      final api = ProviderScope.containerOf(context).read(vaultApiProvider);

      await api.confirmRecovery(widget.recoveryKey, _confirmation.text.trim());

      await api.completeSetup(widget.password);

      if (!mounted) return;

      ProviderScope.containerOf(context)
          .read(vaultSessionProvider.notifier)
          .markUnlocked();

      context.go('/dashboard');
    } catch (error) {
      if (mounted) {
        setState(() => _error = _friendlyError(error));
      }
    } finally {
      if (mounted) {
        setState(() => _busy = false);
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(24),
          child: Center(
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 560),
              child: _BrandCard(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    const _BrandHeader(
                      eyebrow: 'BACKUP KEY',
                      title: 'Save your recovery key',
                      subtitle: 'This key is the only way to recover your vault if you forget your password. Store it somewhere private and secure.',
                    ),
                    const SizedBox(height: 24),
                    SelectableText(
                      widget.recoveryKey,
                      key: const Key('recovery-key'),
                      textAlign: TextAlign.center,
                      style: const TextStyle(
                        color: AppColors.primaryLight,
                        fontSize: 18,
                        fontWeight: FontWeight.w700,
                        letterSpacing: 1.1,
                        height: 1.8,
                      ),
                    ),
                    const SizedBox(height: 18),
                    CheckboxListTile(
                      contentPadding: EdgeInsets.zero,
                      dense: true,
                      value: _saved,
                      onChanged: _busy
                          ? null
                          : (value) {
                              setState(() => _saved = value ?? false);
                            },
                      title: const Text(
                        'I have saved this recovery key somewhere safe.',
                        style: TextStyle(fontSize: 13),
                      ),
                    ),
                    const SizedBox(height: 12),
                    TextField(
                      controller: _confirmation,
                      decoration: const InputDecoration(
                        labelText: 'Enter the recovery key to confirm',
                      ),
                    ),
                    if (_error != null) _InlineError(_error!),
                    const SizedBox(height: 18),
                    ElevatedButton(
                      onPressed: _busy ? null : _confirm,
                      child: _busy
                          ? const SizedBox(
                              height: 18,
                              width: 18,
                              child: CircularProgressIndicator(strokeWidth: 2),
                            )
                          : const Text('Confirm and open vault'),
                    ),
                  ],
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}

class _ResumeSetupScreen extends StatefulWidget {
  const _ResumeSetupScreen();

  @override
  State<_ResumeSetupScreen> createState() => _ResumeSetupScreenState();
}

class _ResumeSetupScreenState extends State<_ResumeSetupScreen> {
  final _password = TextEditingController();

  bool _busy = false;
  String? _error;

  @override
  void dispose() {
    _password.dispose();
    super.dispose();
  }

  Future<void> _resume() async {
    if (_password.text.isEmpty) return;

    setState(() {
      _busy = true;
      _error = null;
    });

    try {
      final api = ProviderScope.containerOf(context).read(vaultApiProvider);

      await api.completeSetup(_password.text);

      if (mounted) {
        ProviderScope.containerOf(context)
            .read(vaultSessionProvider.notifier)
            .markUnlocked();

        context.go('/dashboard');
      }
    } catch (error) {
      if (mounted) {
        setState(() => _error = _friendlyError(error));
      }
    } finally {
      if (mounted) {
        setState(() => _busy = false);
      }
    }
  }

  @override
  Widget build(BuildContext context) => _BrandCard(
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      mainAxisSize: MainAxisSize.min,
      children: [
        const _BrandHeader(
          eyebrow: 'SETUP IN PROGRESS',
          title: 'Finish setting up',
          subtitle: 'Your recovery key is confirmed. Enter your vault password to finish encrypted database setup.',
        ),
        const SizedBox(height: 24),
        _PasswordField(controller: _password, label: 'Vault password'),
        if (_error != null) _InlineError(_error!),
        const SizedBox(height: 20),
        ElevatedButton(
          onPressed: _busy ? null : _resume,
          child: _busy
              ? const CircularProgressIndicator()
              : const Text('Complete setup'),
        ),
      ],
    ),
  );
}

class _UnlockScreen extends StatefulWidget {
  const _UnlockScreen();

  @override
  State<_UnlockScreen> createState() => _UnlockScreenState();
}

class _UnlockScreenState extends State<_UnlockScreen> {
  final _password = TextEditingController();

  bool _busy = false;
  String? _error;

  @override
  void dispose() {
    _password.dispose();
    super.dispose();
  }

  Future<void> _unlock() async {
    if (_password.text.isEmpty) return;

    setState(() {
      _busy = true;
      _error = null;
    });

    try {
      await ProviderScope.containerOf(context)
          .read(vaultApiProvider)
          .unlock(_password.text);

      if (mounted) {
        ProviderScope.containerOf(context)
            .read(vaultSessionProvider.notifier)
            .markUnlocked();

        context.go('/dashboard');
      }
    } catch (error) {
      if (mounted) {
        setState(() => _error = _friendlyError(error));
      }
    } finally {
      if (mounted) {
        setState(() => _busy = false);
      }
    }
  }

  @override
  Widget build(BuildContext context) => _BrandCard(
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      mainAxisSize: MainAxisSize.min,
      children: [
        const _BrandHeader(
          eyebrow: 'WELCOME BACK',
          title: 'Unlock your vault',
          subtitle: 'Enter your password to access your encrypted financial workspace.',
        ),
        const SizedBox(height: 24),
        _PasswordField(
          controller: _password,
          label: 'Vault password',
          onSubmitted: (_) => _unlock(),
        ),
        if (_error != null) _InlineError(_error!),
        const SizedBox(height: 20),
        ElevatedButton(
          onPressed: _busy ? null : _unlock,
          child: _busy
              ? const CircularProgressIndicator()
              : const Text('Unlock vault'),
        ),
      ],
    ),
  );
}

class _BrandCard extends StatelessWidget {
  const _BrandCard({required this.child});

  final Widget child;

  @override
  Widget build(BuildContext context) {
    return Material(
      color: AppColors.surface,
      borderRadius: BorderRadius.circular(18),
      clipBehavior: Clip.antiAlias,
      child: Container(
        padding: const EdgeInsets.all(30),
        decoration: BoxDecoration(
          borderRadius: BorderRadius.circular(18),
          border: Border.all(color: AppColors.border),
        ),
        child: child,
      ),
    );
  }
}

class _BrandHeader extends StatelessWidget {
  const _BrandHeader({
    required this.eyebrow,
    required this.title,
    required this.subtitle,
  });

  final String eyebrow;
  final String title;
  final String subtitle;

  @override
  Widget build(BuildContext context) => Column(
    crossAxisAlignment: CrossAxisAlignment.start,
    children: [
      Row(
        children: [
          Container(
            width: 42,
            height: 42,
            decoration: BoxDecoration(
              color: AppColors.primary,
              borderRadius: BorderRadius.circular(12),
            ),
            child: const Icon(Icons.shield_rounded, color: Color(0xFF061B13)),
          ),
          const SizedBox(width: 12),
          const Text(
            'AEGISVAULT',
            style: TextStyle(fontWeight: FontWeight.bold, letterSpacing: 1.1),
          ),
        ],
      ),
      const SizedBox(height: 28),
      Text(
        eyebrow,
        style: const TextStyle(
          color: AppColors.primary,
          fontSize: 10,
          fontWeight: FontWeight.w700,
          letterSpacing: 1.5,
        ),
      ),
      const SizedBox(height: 9),
      Text(
        title,
        style: const TextStyle(fontSize: 25, fontWeight: FontWeight.bold),
      ),
      const SizedBox(height: 8),
      Text(
        subtitle,
        style: const TextStyle(color: AppColors.textSecondary, height: 1.5),
      ),
    ],
  );
}

class _PasswordField extends StatefulWidget {
  const _PasswordField({
    required this.controller,
    required this.label,
    this.validator,
    this.onSubmitted,
  });

  final TextEditingController controller;
  final String label;
  final String? Function(String?)? validator;
  final ValueChanged<String>? onSubmitted;

  @override
  State<_PasswordField> createState() => _PasswordFieldState();
}

class _PasswordFieldState extends State<_PasswordField> {
  bool _obscure = true;

  @override
  Widget build(BuildContext context) => TextFormField(
    controller: widget.controller,
    obscureText: _obscure,
    validator:
        widget.validator ??
        (value) =>
            (value?.length ?? 0) < 12 ? 'Use at least 12 characters.' : null,
    onFieldSubmitted: widget.onSubmitted,
    decoration: InputDecoration(
      labelText: widget.label,
      suffixIcon: IconButton(
        tooltip: _obscure ? 'Show password' : 'Hide password',
        onPressed: () => setState(() => _obscure = !_obscure),
        icon: Icon(
          _obscure ? Icons.visibility_outlined : Icons.visibility_off_outlined,
        ),
      ),
    ),
  );
}

class _InlineError extends StatelessWidget {
  const _InlineError(this.message);

  final String message;

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.only(top: 12),
    child: Text(
      message,
      style: const TextStyle(color: AppColors.danger, fontSize: 12),
    ),
  );
}

String _friendlyError(Object error) {
  if (error is ApiException &&
      error.message is Map &&
      (error.message as Map).containsKey('detail')) {
    return '${(error.message as Map)['detail']}';
  }

  if (error is ApiException && error.message is String) {
    return error.message as String;
  }

  return 'Could not connect to the vault service. Check that the backend is running and try again.';
}
