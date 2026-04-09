import 'dart:convert';
import 'package:shared_preferences/shared_preferences.dart';
import '../models/ban_transaction.dart';

/// Local wallet persistence via SharedPreferences.
/// Keys are stored under 'ban_*' namespace.
/// Private key never leaves the device.
class WalletStorage {
  static const _keyAddress = 'ban_address';
  static const _keyPrivateKey = 'ban_private_key';
  static const _keyPublicKey = 'ban_public_key';
  static const _keyBalance = 'ban_balance';
  static const _keyTotalMined = 'ban_total_mined';
  static const _keyTransferCount = 'ban_transfer_count';
  static const _keyHistory = 'ban_history';

  static Future<void> save({
    required String address,
    required String privateKeyHex,
    required String publicKeyHex,
  }) async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(_keyAddress, address);
    await prefs.setString(_keyPrivateKey, privateKeyHex);
    await prefs.setString(_keyPublicKey, publicKeyHex);
    await prefs.setDouble(_keyBalance, 0.0);
    await prefs.setDouble(_keyTotalMined, 0.0);
    await prefs.setInt(_keyTransferCount, 0);
  }

  /// Returns wallet data map, or null if no wallet exists yet.
  static Future<Map<String, dynamic>?> load() async {
    final prefs = await SharedPreferences.getInstance();
    final address = prefs.getString(_keyAddress);
    if (address == null) return null;

    return {
      'address': address,
      'balance': prefs.getDouble(_keyBalance) ?? 0.0,
      'total_mined': prefs.getDouble(_keyTotalMined) ?? 0.0,
      'transfer_count': prefs.getInt(_keyTransferCount) ?? 0,
    };
  }

  /// Returns private + public key hex for signing.
  static Future<Map<String, String>?> loadKeys() async {
    final prefs = await SharedPreferences.getInstance();
    final pk = prefs.getString(_keyPrivateKey);
    final pub = prefs.getString(_keyPublicKey);
    if (pk == null || pub == null) return null;
    return {'private_key': pk, 'public_key': pub};
  }

  static Future<void> updateBalance(
    double balance, {
    double? totalMined,
  }) async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.setDouble(_keyBalance, balance);
    if (totalMined != null) {
      await prefs.setDouble(_keyTotalMined, totalMined);
    }
  }

  static Future<bool> hasTransaction(String id) async {
    final prefs = await SharedPreferences.getInstance();
    final raw = prefs.getString(_keyHistory);
    if (raw == null) return false;

    final list = json.decode(raw) as List<dynamic>;
    return list.any((e) => (e as Map<String, dynamic>)['id'] == id);
  }

  static Future<void> addTransaction(BanTransaction tx) async {
    final prefs = await SharedPreferences.getInstance();
    final raw = prefs.getString(_keyHistory);
    final list = raw != null
        ? (json.decode(raw) as List<dynamic>)
        : <dynamic>[];

    // Deduplicate by id
    final existingIndex = list.indexWhere(
      (e) => (e as Map<String, dynamic>)['id'] == tx.id,
    );
    final isNewTransaction = existingIndex == -1;
    if (!isNewTransaction) {
      list.removeAt(existingIndex);
    }
    list.insert(0, _txToMap(tx));

    // Cap at 200 entries
    if (list.length > 200) list.removeRange(200, list.length);

    await prefs.setString(_keyHistory, json.encode(list));

    final count = prefs.getInt(_keyTransferCount) ?? 0;
    if (tx.type != TransactionType.mine && isNewTransaction) {
      await prefs.setInt(_keyTransferCount, count + 1);
    }
  }

  static Future<List<BanTransaction>> loadHistory() async {
    final prefs = await SharedPreferences.getInstance();
    final raw = prefs.getString(_keyHistory);
    if (raw == null) return [];

    final list = json.decode(raw) as List<dynamic>;
    return list
        .map((e) => BanTransaction.fromMap(e as Map<String, dynamic>))
        .toList();
  }

  static Map<String, dynamic> _txToMap(BanTransaction tx) => {
        'id': tx.id,
        'type': tx.type == TransactionType.mine
            ? 'mine'
            : tx.type == TransactionType.received
                ? 'transfer'
                : 'transfer',
        'direction': tx.type == TransactionType.received
            ? 'in'
            : tx.type == TransactionType.sent
                ? 'out'
                : null,
        'amount': tx.amount.abs(),
        'timestamp': tx.timestamp,
        'counterparty': tx.counterparty,
        'memo': tx.memo,
      };
}
