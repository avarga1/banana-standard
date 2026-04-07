import 'dart:async';
import 'package:flutter/foundation.dart';
import '../models/ban_transaction.dart';
import '../models/wallet_state.dart';
import '../src/rust/api.dart';
import '../storage/wallet_storage.dart';

/// BAN wallet state — fully on-device.
/// Crypto + mining run in Rust. No server required.
class BanService extends ChangeNotifier {
  WalletState _wallet = WalletState.empty();
  MiningStats _mining = MiningStats.idle();
  List<BanTransaction> _history = [];
  bool _isInitialized = false;
  bool _stopMining = false;

  WalletState get wallet => _wallet;
  MiningStats get mining => _mining;
  List<BanTransaction> get history => _history;
  bool get isConnected => _isInitialized;
  double get balance => _wallet.balance;
  String get address => _wallet.address;
  bool get isMining => _mining.isMining;
  int get hashRate => _mining.hashRate;

  BanService() {
    _init();
  }

  Future<void> _init() async {
    await _loadOrCreateWallet();
    _isInitialized = true;
    notifyListeners();
  }

  // ─── Wallet ──────────────────────────────────────────────────────────────

  Future<void> _loadOrCreateWallet() async {
    final stored = await WalletStorage.load();
    if (stored == null) {
      final keys = await generateWallet();
      await WalletStorage.save(
        address: keys.address,
        privateKeyHex: keys.privateKeyHex,
        publicKeyHex: keys.publicKeyHex,
      );
      _wallet = WalletState(balance: 0, address: keys.address, totalMined: 0, transferCount: 0);
    } else {
      _wallet = WalletState(
        balance: stored['balance'] as double? ?? 0,
        address: stored['address'] as String,
        totalMined: stored['total_mined'] as double? ?? 0,
        transferCount: stored['transfer_count'] as int? ?? 0,
      );
    }
    _history = await WalletStorage.loadHistory();
  }

  Future<void> refresh() async {
    final stored = await WalletStorage.load();
    if (stored == null) return;
    _wallet = WalletState(
      balance: stored['balance'] as double? ?? 0,
      address: stored['address'] as String,
      totalMined: stored['total_mined'] as double? ?? 0,
      transferCount: stored['transfer_count'] as int? ?? 0,
    );
    _history = await WalletStorage.loadHistory();
    notifyListeners();
  }

  // ─── Mining ───────────────────────────────────────────────────────────────

  Future<void> startMining({int difficulty = 2}) async {
    if (_mining.isMining) return;
    _stopMining = false;
    _mining = MiningStats(isMining: true, hashRate: 0, totalHashes: 0, difficulty: difficulty);
    notifyListeners();
    _mineLoop(difficulty);
  }

  void _mineLoop(int difficulty) async {
    int totalHashes = 0;
    final sw = Stopwatch()..start();

    while (!_stopMining) {
      // flutter_rust_bridge runs Rust on a thread pool — non-blocking for UI
      final result = await mineOnce(address: _wallet.address, difficulty: difficulty);
      if (_stopMining) break;

      totalHashes++;
      final rate = sw.elapsedMilliseconds > 0
          ? (totalHashes * 1000 / sw.elapsedMilliseconds).round()
          : 0;

      final newBalance = _wallet.balance + result.banEarned;
      final newMined = _wallet.totalMined + result.banEarned;
      await WalletStorage.updateBalance(newBalance, totalMined: newMined);

      final tx = BanTransaction(
        id: 'mine-${result.nonce}',
        type: TransactionType.mine,
        amount: result.banEarned,
        timestamp: DateTime.now().millisecondsSinceEpoch / 1000.0,
      );
      await WalletStorage.addTransaction(tx);

      _wallet = WalletState(balance: newBalance, address: _wallet.address, totalMined: newMined, transferCount: _wallet.transferCount);
      _mining = MiningStats(isMining: true, hashRate: rate, totalHashes: totalHashes, difficulty: difficulty);
      _history = [tx, ..._history].take(50).toList();
      notifyListeners();
    }
  }

  Future<void> stopMining() async {
    _stopMining = true;
    _mining = MiningStats.idle();
    notifyListeners();
  }

  // ─── Send / Receive ───────────────────────────────────────────────────────

  Future<String?> send(double amount, {String memo = ''}) async {
    if (amount <= 0 || amount > _wallet.balance) return null;
    final keys = await WalletStorage.loadKeys();
    if (keys == null) return null;

    final txId = await newTxId();
    final qr = await createQr(
      txId: txId,
      fromAddress: _wallet.address,
      amount: amount,
      memo: memo,
      privateKeyHex: keys['private_key']!,
      publicKeyHex: keys['public_key']!,
    );

    final newBalance = _wallet.balance - amount;
    await WalletStorage.updateBalance(newBalance);
    final tx = BanTransaction(
      id: txId, type: TransactionType.sent, amount: -amount,
      timestamp: DateTime.now().millisecondsSinceEpoch / 1000.0, memo: memo,
    );
    await WalletStorage.addTransaction(tx);
    _wallet = WalletState(balance: newBalance, address: _wallet.address, totalMined: _wallet.totalMined, transferCount: _wallet.transferCount + 1);
    _history = [tx, ..._history].take(50).toList();
    notifyListeners();
    return qr;
  }

  Future<Map<String, dynamic>?> previewReceive(String qrData) async {
    try {
      final p = await decodeQr(qrString: qrData);
      if (p.fromAddress == _wallet.address) {
        return {
          'valid': false,
          'error': 'You cannot receive your own transfer on the same wallet.',
        };
      }

      if (await WalletStorage.hasTransaction(p.id)) {
        return {
          'valid': false,
          'error': 'This transfer was already claimed on this device.',
        };
      }

      return {
        'valid': true,
        'id': p.id,
        'amount': p.amount,
        'from_address': p.fromAddress,
        'memo': p.memo,
      };
    } catch (e) {
      return {'valid': false, 'error': e.toString()};
    }
  }

  Future<Map<String, dynamic>?> receive(String qrData) async {
    final QrPayload p;
    try {
      p = await decodeQr(qrString: qrData);
    } catch (e) {
      return {'success': false, 'error': e.toString()};
    }

    if (p.fromAddress == _wallet.address) {
      return {
        'success': false,
        'error': 'You cannot receive your own transfer on the same wallet.',
      };
    }

    if (await WalletStorage.hasTransaction(p.id)) {
      return {
        'success': false,
        'error': 'This transfer was already claimed on this device.',
      };
    }

    final newBalance = _wallet.balance + p.amount;
    await WalletStorage.updateBalance(newBalance);
    final tx = BanTransaction(
      id: p.id, type: TransactionType.received, amount: p.amount,
      timestamp: p.timestamp, counterparty: p.fromAddress, memo: p.memo,
    );
    await WalletStorage.addTransaction(tx);
    _wallet = WalletState(balance: newBalance, address: _wallet.address, totalMined: _wallet.totalMined, transferCount: _wallet.transferCount + 1);
    _history = [tx, ..._history].take(50).toList();
    notifyListeners();
    return {'success': true, 'amount': p.amount, 'new_balance': newBalance};
  }
}
