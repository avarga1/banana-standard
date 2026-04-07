import 'dart:math' as math;
import 'package:flutter/material.dart';

/// Z-axis ASCII banana rush. Floating fruit flying toward you.
/// Forked from kai_three Starfield — dots replaced with banana glyphs.
class BananaField extends StatefulWidget {
  final Widget? child;
  final int count;
  final double speed;

  const BananaField({
    super.key,
    this.child,
    this.count = 40,
    this.speed = 0.4,
  });

  @override
  State<BananaField> createState() => _BananaFieldState();
}

class _BananaFieldState extends State<BananaField>
    with SingleTickerProviderStateMixin {
  late AnimationController _controller;
  late List<_Banana> _bananas;
  final _rng = math.Random(42);

  @override
  void initState() {
    super.initState();
    _controller = AnimationController(
      vsync: this,
      duration: const Duration(seconds: 60),
    )..repeat();
    _bananas = _spawn(widget.count);
  }

  List<_Banana> _spawn(int count) => List.generate(
        count,
        (_) => _Banana(
          x: (_rng.nextDouble() - 0.5) * 2,
          y: (_rng.nextDouble() - 0.5) * 2,
          z: _rng.nextDouble(),
          glyph: _glyphs[_rng.nextInt(_glyphs.length)],
          brightness: 0.3 + _rng.nextDouble() * 0.7,
        ),
      );

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Stack(
      fit: StackFit.expand,
      children: [
        AnimatedBuilder(
          animation: _controller,
          builder: (_, __) => CustomPaint(
            painter: _BananaFieldPainter(
              bananas: _bananas,
              speed: widget.speed,
            ),
            size: Size.infinite,
          ),
        ),
        if (widget.child != null) widget.child!,
      ],
    );
  }
}

// ─────────────────────────────────────────────────────────────────────────────

const List<String> _glyphs = [
  '🍌',
  'BAN',
  '(_/)',
  '~🍌~',
  '/🍌\\',
  '1 BAN',
  '🍌=🍌',
];

class _Banana {
  double x, y, z;
  final String glyph;
  final double brightness;

  _Banana({
    required this.x,
    required this.y,
    required this.z,
    required this.glyph,
    required this.brightness,
  });
}

class _BananaFieldPainter extends CustomPainter {
  final List<_Banana> bananas;
  final double speed;

  static final _rng = math.Random(42);

  _BananaFieldPainter({required this.bananas, required this.speed});

  @override
  void paint(Canvas canvas, Size size) {
    final cx = size.width / 2;
    final cy = size.height / 2;
    final dt = speed * 0.004;

    for (final b in bananas) {
      b.z -= dt;
      if (b.z <= 0.001) {
        b.x = (_rng.nextDouble() - 0.5) * 2;
        b.y = (_rng.nextDouble() - 0.5) * 2;
        b.z = 1.0;
      }

      final scale = 1.0 / b.z;
      final sx = cx + b.x * scale * cx;
      final sy = cy + b.y * scale * cy;

      if (sx < -60 || sx > size.width + 60 || sy < -60 || sy > size.height + 60) {
        b.z = 1.0;
        continue;
      }

      final depthFade = (1.0 - b.z).clamp(0.0, 1.0);
      final alpha = (depthFade * b.brightness * 0.55).clamp(0.0, 0.55);
      final fontSize = (8 + depthFade * 18).clamp(8.0, 26.0);

      final tp = TextPainter(
        text: TextSpan(
          text: b.glyph,
          style: TextStyle(
            fontSize: fontSize,
            color: const Color(0xFFFFE135).withValues(alpha: alpha),
            fontFamily: 'monospace',
            fontWeight: FontWeight.w600,
          ),
        ),
        textDirection: TextDirection.ltr,
      )..layout();

      tp.paint(canvas, Offset(sx - tp.width / 2, sy - tp.height / 2));

      // Glow on close objects
      if (depthFade > 0.75 && b.brightness > 0.6) {
        final glowPainter = TextPainter(
          text: TextSpan(
            text: b.glyph,
            style: TextStyle(
              fontSize: fontSize * 1.4,
              color: const Color(0xFFFFE135).withValues(alpha: alpha * 0.15),
              fontFamily: 'monospace',
              foreground: Paint()
                ..maskFilter = const MaskFilter.blur(BlurStyle.normal, 8),
            ),
          ),
          textDirection: TextDirection.ltr,
        )..layout();
        glowPainter.paint(
          canvas,
          Offset(sx - glowPainter.width / 2, sy - glowPainter.height / 2),
        );
      }
    }
  }

  @override
  bool shouldRepaint(_BananaFieldPainter old) => true;
}
