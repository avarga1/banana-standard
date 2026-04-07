import 'package:flutter/material.dart';
import '../constants.dart';
import '../models/ban_transaction.dart';

class HistoryItem extends StatelessWidget {
  final BanTransaction tx;

  const HistoryItem({super.key, required this.tx});

  @override
  Widget build(BuildContext context) {
    final (icon, color, label) = _style(tx.type);

    return Container(
      margin: const EdgeInsets.symmetric(horizontal: 20, vertical: 4),
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: BanConstants.cardDark,
        borderRadius: BorderRadius.circular(12),
      ),
      child: Row(
        children: [
          Container(
            padding: const EdgeInsets.all(10),
            decoration: BoxDecoration(
              color: color.withValues(alpha: 0.2),
              borderRadius: BorderRadius.circular(12),
            ),
            child: Icon(icon, color: color, size: 20),
          ),
          const SizedBox(width: 16),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  label,
                  style: const TextStyle(
                    color: Colors.white,
                    fontWeight: FontWeight.bold,
                  ),
                ),
                Text(
                  tx.relativeTime,
                  style: const TextStyle(color: Colors.white38, fontSize: 12),
                ),
              ],
            ),
          ),
          Text(
            '${tx.isCredit ? '+' : '-'}${tx.amount.toStringAsFixed(2)} BAN',
            style: TextStyle(
              color: tx.isCredit ? Colors.green : Colors.orange,
              fontWeight: FontWeight.bold,
              fontSize: 16,
            ),
          ),
        ],
      ),
    );
  }

  (IconData, Color, String) _style(TransactionType type) => switch (type) {
        TransactionType.mine => (
            Icons.hardware_rounded,
            BanConstants.bananaYellow,
            'Mined',
          ),
        TransactionType.received => (
            Icons.arrow_downward_rounded,
            Colors.green,
            'Received',
          ),
        TransactionType.sent => (
            Icons.arrow_upward_rounded,
            Colors.orange,
            'Sent',
          ),
        TransactionType.unknown => (Icons.circle, Colors.grey, 'Unknown'),
      };
}
