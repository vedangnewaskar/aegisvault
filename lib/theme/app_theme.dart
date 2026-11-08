
import 'package:flutter/material.dart';

// AegisVault Version 2.0 — Premium Dark Fintech Theme

class AppColors {
  static const background = Color(0xFF090E12);
  static const surface = Color(0xFF131C23);
  static const surfaceLight = Color(0xFF19242D);
  static const primary = Color(0xFF19C784);
  static const primaryLight = Color(0xFF48DDA2);

  static const textPrimary = Color(0xFFF4F7FA);
  static const textSecondary = Color(0xFF91A0AD);

  static const border = Color(0xFF26343F);

  static const success = Color(0xFF19C784);
  static const danger = Color(0xFFFF647C);
  static const warning = Color(0xFFFFBD59);
  static const info = Color(0xFF55A8FF);
}

final appTheme = ThemeData(
  useMaterial3: true,
  brightness: Brightness.dark,

  scaffoldBackgroundColor: AppColors.background,

  colorScheme: const ColorScheme.dark(
    primary: AppColors.primary,
    onPrimary: Color(0xFF061B13),
    secondary: AppColors.info,
    surface: AppColors.surface,
    onSurface: AppColors.textPrimary,
    error: AppColors.danger,
    onError: Colors.white,
  ),

  // General icon styling
  iconTheme: const IconThemeData(
    color: AppColors.textSecondary,
    size: 21,
  ),

  // App bar
  appBarTheme: const AppBarTheme(
    backgroundColor: AppColors.background,
    foregroundColor: AppColors.textPrimary,
    elevation: 0,
    centerTitle: false,
    surfaceTintColor: Colors.transparent,
    titleTextStyle: TextStyle(
      fontSize: 20,
      fontWeight: FontWeight.w700,
      color: AppColors.textPrimary,
    ),
  ),

  // Cards and panels
  cardTheme: CardThemeData(
    color: AppColors.surface,
    elevation: 0,
    margin: EdgeInsets.zero,
    shape: RoundedRectangleBorder(
      borderRadius: BorderRadius.circular(16),
      side: const BorderSide(
        color: AppColors.border,
        width: 0.8,
      ),
    ),
  ),

  // Typography
  textTheme: const TextTheme(
    displayLarge: TextStyle(
      fontSize: 36,
      fontWeight: FontWeight.bold,
      color: AppColors.textPrimary,
      letterSpacing: -1.2,
    ),
    headlineLarge: TextStyle(
      fontSize: 30,
      fontWeight: FontWeight.bold,
      color: AppColors.textPrimary,
      letterSpacing: -0.8,
    ),
    headlineMedium: TextStyle(
      fontSize: 25,
      fontWeight: FontWeight.w700,
      color: AppColors.textPrimary,
    ),
    headlineSmall: TextStyle(
      fontSize: 22,
      fontWeight: FontWeight.w600,
      color: AppColors.textPrimary,
    ),
    titleLarge: TextStyle(
      fontSize: 19,
      fontWeight: FontWeight.w600,
      color: AppColors.textPrimary,
    ),
    titleMedium: TextStyle(
      fontSize: 16,
      fontWeight: FontWeight.w600,
      color: AppColors.textPrimary,
    ),
    titleSmall: TextStyle(
      fontSize: 14,
      fontWeight: FontWeight.w600,
      color: AppColors.textPrimary,
    ),
    bodyLarge: TextStyle(
      fontSize: 15,
      color: AppColors.textPrimary,
    ),
    bodyMedium: TextStyle(
      fontSize: 13,
      color: AppColors.textSecondary,
    ),
    bodySmall: TextStyle(
      fontSize: 12,
      color: AppColors.textSecondary,
    ),
    labelLarge: TextStyle(
      fontSize: 14,
      fontWeight: FontWeight.w600,
      color: AppColors.textPrimary,
    ),
  ),

  // Buttons
  elevatedButtonTheme: ElevatedButtonThemeData(
    style: ElevatedButton.styleFrom(
      backgroundColor: AppColors.primary,
      foregroundColor: const Color(0xFF061B13),
      elevation: 0,
      padding: const EdgeInsets.symmetric(
        horizontal: 22,
        vertical: 16,
      ),
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(10),
      ),
      textStyle: const TextStyle(
        fontSize: 14,
        fontWeight: FontWeight.w600,
      ),
    ),
  ),

  outlinedButtonTheme: OutlinedButtonThemeData(
    style: OutlinedButton.styleFrom(
      foregroundColor: AppColors.textPrimary,
      side: const BorderSide(color: AppColors.border),
      padding: const EdgeInsets.symmetric(
        horizontal: 20,
        vertical: 15,
      ),
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(10),
      ),
    ),
  ),

  // Input fields
  inputDecorationTheme: InputDecorationTheme(
    filled: true,
    fillColor: AppColors.surfaceLight,
    hintStyle: const TextStyle(
      color: AppColors.textSecondary,
      fontSize: 13,
    ),
    contentPadding: const EdgeInsets.symmetric(
      horizontal: 16,
      vertical: 16,
    ),
    border: OutlineInputBorder(
      borderRadius: BorderRadius.circular(10),
      borderSide: const BorderSide(color: AppColors.border),
    ),
    enabledBorder: OutlineInputBorder(
      borderRadius: BorderRadius.circular(10),
      borderSide: const BorderSide(color: AppColors.border),
    ),
    focusedBorder: OutlineInputBorder(
      borderRadius: BorderRadius.circular(10),
      borderSide: const BorderSide(
        color: AppColors.primary,
        width: 1.5,
      ),
    ),
  ),

  // Dividers
  dividerTheme: const DividerThemeData(
    color: AppColors.border,
    thickness: 0.8,
    space: 24,
  ),

  // Navigation
  navigationRailTheme: const NavigationRailThemeData(
    backgroundColor: AppColors.surface,
    selectedIconTheme: IconThemeData(
      color: AppColors.primary,
    ),
    unselectedIconTheme: IconThemeData(
      color: AppColors.textSecondary,
    ),
    selectedLabelTextStyle: TextStyle(
      color: AppColors.primary,
      fontWeight: FontWeight.w600,
    ),
    unselectedLabelTextStyle: TextStyle(
      color: AppColors.textSecondary,
    ),
  ),

  // Tooltips
  tooltipTheme: TooltipThemeData(
    decoration: BoxDecoration(
      color: AppColors.surfaceLight,
      borderRadius: BorderRadius.circular(8),
      border: Border.all(color: AppColors.border),
    ),
    textStyle: const TextStyle(
      color: AppColors.textPrimary,
      fontSize: 12,
    ),
  ),
);
