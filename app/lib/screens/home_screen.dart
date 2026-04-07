import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../services/ban_service.dart';
import '../widgets/banana_field.dart';
import '../widgets/balance_card.dart';
import '../widgets/history_item.dart';
import '../widgets/action_button.dart';
import '../constants.dart';
import 'mining_screen.dart';
import 'send_screen.dart';
import 'receive_screen.dart';

class HomeScreen extends StatelessWidget {
  const HomeScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: Consumer<BanService>(
        builder: (context, ban, _) {
          return BananaField(
            child: SafeArea(
              child: RefreshIndicator(
                onRefresh: ban.refresh,
                child: CustomScrollView(
                  slivers: [
                    SliverToBoxAdapter(child: _Header(ban: ban)),
                    SliverToBoxAdapter(child: BalanceCard(wallet: ban.wallet)),
                    SliverToBoxAdapter(child: _Actions(ban: ban)),
                    if (ban.isMining)
                      SliverToBoxAdapter(child: _MiningBadge(ban: ban)),
                    const SliverToBoxAdapter(
                      child: Padding(
                        padding: EdgeInsets.fromLTRB(20, 24, 20, 8),
                        child: Text(
                          'HISTORY',
                          style: TextStyle(
                            color: Colors.white54,
                            fontSize: 12,
                            fontWeight: FontWeight.bold,
                            letterSpacing: 2,
                          ),
                        ),
                      ),
                    ),
                    ban.history.isEmpty
                        ? const SliverToBoxAdapter(child: _EmptyHistory())
                        : SliverList(
                            delegate: SliverChildBuilderDelegate(
                              (_, i) => HistoryItem(tx: ban.history[i]),
                              childCount: ban.history.length,
                            ),
                          ),
                    const SliverToBoxAdapter(child: SizedBox(height: 100)),
                  ],
                ),
              ),
            ),
          );
        },
      ),
    );
  }
}

class _Header extends StatelessWidget {
  final BanService ban;
  const _Header({required this.ban});

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.all(20),
      child: Row(
        children: [
          const Text('🍌', style: TextStyle(fontSize: 32)),
          const SizedBox(width: 12),
          const Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                'BAN',
                style: TextStyle(
                  color: Colors.white,
                  fontSize: 24,
                  fontWeight: FontWeight.bold,
                ),
              ),
              Text(
                'The Banana Standard',
                style: TextStyle(color: Colors.white54, fontSize: 12),
              ),
            ],
          ),
          const Spacer(),
          _ConnectionBadge(connected: ban.isConnected),
        ],
      ),
    );
  }
}

class _ConnectionBadge extends StatelessWidget {
  final bool connected;
  const _ConnectionBadge({required this.connected});

  @override
  Widget build(BuildContext context) {
    final color = connected ? Colors.green : Colors.red;
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
      decoration: BoxDecoration(
        color: color.withValues(alpha: 0.2),
        borderRadius: BorderRadius.circular(20),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Container(
            width: 8,
            height: 8,
            decoration: BoxDecoration(color: color, shape: BoxShape.circle),
          ),
          const SizedBox(width: 6),
          Text(
            connected ? 'Connected' : 'Offline',
            style: TextStyle(color: color, fontSize: 12),
          ),
        ],
      ),
    );
  }
}

class _Actions extends StatelessWidget {
  final BanService ban;
  const _Actions({required this.ban});

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.all(20),
      child: Row(
        children: [
          Expanded(
            child: ActionButton(
              icon: Icons.arrow_upward_rounded,
              label: 'Send',
              color: Colors.orange,
              onTap: () => Navigator.push(
                context,
                MaterialPageRoute(builder: (_) => const SendScreen()),
              ),
            ),
          ),
          const SizedBox(width: 12),
          Expanded(
            child: ActionButton(
              icon: Icons.arrow_downward_rounded,
              label: 'Receive',
              color: Colors.green,
              onTap: () => Navigator.push(
                context,
                MaterialPageRoute(builder: (_) => const ReceiveScreen()),
              ),
            ),
          ),
          const SizedBox(width: 12),
          Expanded(
            child: ActionButton(
              icon: Icons.hardware_rounded,
              label: 'Mine',
              color: BanConstants.bananaYellow,
              onTap: () => Navigator.push(
                context,
                MaterialPageRoute(builder: (_) => const MiningScreen()),
              ),
            ),
          ),
        ],
      ),
    );
  }
}

class _MiningBadge extends StatelessWidget {
  final BanService ban;
  const _MiningBadge({required this.ban});

  @override
  Widget build(BuildContext context) {
    return Container(
      margin: const EdgeInsets.symmetric(horizontal: 20),
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.green.withValues(alpha: 0.1),
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: Colors.green.withValues(alpha: 0.3)),
      ),
      child: Row(
        children: [
          const SizedBox(
            width: 24,
            height: 24,
            child: CircularProgressIndicator(
              strokeWidth: 2,
              valueColor: AlwaysStoppedAnimation(Colors.green),
            ),
          ),
          const SizedBox(width: 16),
          const Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  'Mining Active',
                  style: TextStyle(
                    color: Colors.green,
                    fontWeight: FontWeight.bold,
                  ),
                ),
                Text(
                  'Earning BAN...',
                  style: TextStyle(color: Colors.green, fontSize: 12),
                ),
              ],
            ),
          ),
          Text(
            '${ban.hashRate} H/s',
            style: const TextStyle(
              color: Colors.green,
              fontFamily: 'monospace',
            ),
          ),
        ],
      ),
    );
  }
}

class _EmptyHistory extends StatelessWidget {
  const _EmptyHistory();

  @override
  Widget build(BuildContext context) {
    return const Center(
      child: Padding(
        padding: EdgeInsets.all(40),
        child: Text(
          'No transactions yet.\nStart mining! ⛏️',
          textAlign: TextAlign.center,
          style: TextStyle(color: Colors.white54),
        ),
      ),
    );
  }
}
