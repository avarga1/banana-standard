import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../services/ban_service.dart';

class MiningScreen extends StatefulWidget {
  const MiningScreen({super.key});

  @override
  State<MiningScreen> createState() => _MiningScreenState();
}

class _MiningScreenState extends State<MiningScreen>
    with SingleTickerProviderStateMixin {
  late AnimationController _pulseController;
  int _difficulty = 2;
  
  @override
  void initState() {
    super.initState();
    _pulseController = AnimationController(
      vsync: this,
      duration: const Duration(seconds: 2),
    )..repeat(reverse: true);
  }
  
  @override
  void dispose() {
    _pulseController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('⛏️ Mining'),
        leading: IconButton(
          icon: const Icon(Icons.arrow_back),
          onPressed: () => Navigator.pop(context),
        ),
      ),
      body: Consumer<BanService>(
        builder: (context, ban, _) {
          return Padding(
            padding: const EdgeInsets.all(20),
            child: Column(
              children: [
                const Spacer(),
                
                // Mining Animation
                AnimatedBuilder(
                  animation: _pulseController,
                  builder: (context, child) {
                    return Transform.scale(
                      scale: ban.isMining 
                          ? 1.0 + (_pulseController.value * 0.1)
                          : 1.0,
                      child: Container(
                        width: 200,
                        height: 200,
                        decoration: BoxDecoration(
                          shape: BoxShape.circle,
                          color: ban.isMining
                              ? const Color(0xFFFFE135).withValues(alpha: 0.2)
                              : Colors.white.withValues(alpha: 0.05),
                          border: Border.all(
                            color: ban.isMining
                                ? const Color(0xFFFFE135)
                                : Colors.white24,
                            width: 3,
                          ),
                          boxShadow: ban.isMining
                              ? [
                                  BoxShadow(
                                    color: const Color(0xFFFFE135)
                                        .withValues(alpha: 0.3 * _pulseController.value),
                                    blurRadius: 40,
                                    spreadRadius: 10,
                                  ),
                                ]
                              : null,
                        ),
                        child: Center(
                          child: Text(
                            '🍌',
                            style: TextStyle(
                              fontSize: ban.isMining ? 80 : 60,
                            ),
                          ),
                        ),
                      ),
                    );
                  },
                ),
                
                const SizedBox(height: 40),
                
                // Status
                Text(
                  ban.isMining ? 'Mining...' : 'Ready to Mine',
                  style: TextStyle(
                    color: ban.isMining
                        ? const Color(0xFFFFE135)
                        : Colors.white54,
                    fontSize: 24,
                    fontWeight: FontWeight.bold,
                  ),
                ),
                
                const SizedBox(height: 8),
                
                if (ban.isMining)
                  Text(
                    '${ban.hashRate} H/s',
                    style: const TextStyle(
                      color: Colors.white38,
                      fontSize: 16,
                      fontFamily: 'monospace',
                    ),
                  ),
                
                const SizedBox(height: 40),
                
                // Stats
                Container(
                  padding: const EdgeInsets.all(20),
                  decoration: BoxDecoration(
                    color: const Color(0xFF2A2A2A),
                    borderRadius: BorderRadius.circular(16),
                  ),
                  child: Column(
                    children: [
                      _StatRow(
                        label: 'Total Mined',
                        value: '${ban.wallet.totalMined.toStringAsFixed(2)} BAN',
                      ),
                      const Divider(color: Colors.white12),
                      _StatRow(
                        label: 'Current Balance',
                        value: '${ban.balance.toStringAsFixed(2)} BAN',
                      ),
                      const Divider(color: Colors.white12),
                      _StatRow(
                        label: 'Difficulty',
                        value: _difficultyLabel(_difficulty),
                      ),
                    ],
                  ),
                ),
                
                const SizedBox(height: 20),
                
                // Difficulty Selector
                if (!ban.isMining)
                  Row(
                    mainAxisAlignment: MainAxisAlignment.center,
                    children: [
                      _DifficultyButton(
                        label: 'Easy',
                        selected: _difficulty == 2,
                        onTap: () => setState(() => _difficulty = 2),
                      ),
                      const SizedBox(width: 12),
                      _DifficultyButton(
                        label: 'Medium',
                        selected: _difficulty == 3,
                        onTap: () => setState(() => _difficulty = 3),
                      ),
                      const SizedBox(width: 12),
                      _DifficultyButton(
                        label: 'Hard',
                        selected: _difficulty == 4,
                        onTap: () => setState(() => _difficulty = 4),
                      ),
                    ],
                  ),
                
                const Spacer(),
                
                // Mine Button
                SizedBox(
                  width: double.infinity,
                  height: 60,
                  child: ElevatedButton(
                    onPressed: () async {
                      if (ban.isMining) {
                        await ban.stopMining();
                      } else {
                        await ban.startMining(difficulty: _difficulty);
                      }
                    },
                    style: ElevatedButton.styleFrom(
                      backgroundColor: ban.isMining
                          ? Colors.red
                          : const Color(0xFFFFE135),
                      foregroundColor: Colors.black,
                      shape: RoundedRectangleBorder(
                        borderRadius: BorderRadius.circular(16),
                      ),
                    ),
                    child: Text(
                      ban.isMining ? 'STOP MINING' : 'START MINING',
                      style: const TextStyle(
                        fontSize: 18,
                        fontWeight: FontWeight.bold,
                      ),
                    ),
                  ),
                ),
                
                const SizedBox(height: 20),
              ],
            ),
          );
        },
      ),
    );
  }
  
  String _difficultyLabel(int diff) {
    switch (diff) {
      case 2: return 'Easy (0.1 BAN/mine)';
      case 3: return 'Medium (0.15 BAN/mine)';
      case 4: return 'Hard (0.225 BAN/mine)';
      default: return 'Unknown';
    }
  }
}

class _StatRow extends StatelessWidget {
  final String label;
  final String value;
  
  const _StatRow({required this.label, required this.value});
  
  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 8),
      child: Row(
        mainAxisAlignment: MainAxisAlignment.spaceBetween,
        children: [
          Text(
            label,
            style: const TextStyle(color: Colors.white54),
          ),
          Text(
            value,
            style: const TextStyle(
              color: Colors.white,
              fontWeight: FontWeight.bold,
            ),
          ),
        ],
      ),
    );
  }
}

class _DifficultyButton extends StatelessWidget {
  final String label;
  final bool selected;
  final VoidCallback onTap;
  
  const _DifficultyButton({
    required this.label,
    required this.selected,
    required this.onTap,
  });
  
  @override
  Widget build(BuildContext context) {
    return GestureDetector(
      onTap: onTap,
      child: Container(
          padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 10),
          decoration: BoxDecoration(
            color: selected
                ? const Color(0xFFFFE135).withValues(alpha: 0.2)
                : Colors.white.withValues(alpha: 0.05),
          borderRadius: BorderRadius.circular(20),
          border: Border.all(
            color: selected
                ? const Color(0xFFFFE135)
                : Colors.white24,
          ),
        ),
        child: Text(
          label,
          style: TextStyle(
            color: selected ? const Color(0xFFFFE135) : Colors.white54,
            fontWeight: selected ? FontWeight.bold : FontWeight.normal,
          ),
        ),
      ),
    );
  }
}


















