
import 'package:flutter/material.dart';
import '../../theme/app_theme.dart';
import '../../core/network/backend_status_card.dart';

class DashboardScreen extends StatefulWidget {
  const DashboardScreen({super.key});

  @override
  State<DashboardScreen> createState() => _DashboardScreenState();
}

class _DashboardScreenState extends State<DashboardScreen> {
  int selectedIndex = 0;

  final List<_NavItem> navigationItems = [
    _NavItem('Overview', Icons.grid_view_rounded),
    _NavItem('Finance Management', Icons.account_balance_wallet_outlined),
    _NavItem('Investments', Icons.trending_up_rounded),
    _NavItem('Assets & Liabilities', Icons.domain_outlined),
    _NavItem('Document Vault', Icons.folder_open_rounded),
    _NavItem('AI Assistant', Icons.auto_awesome_rounded),
  ];

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: Row(
        children: [
          _buildSidebar(),
          Expanded(
            child: Column(
              children: [
                _buildTopBar(),
                Expanded(
                  child: selectedIndex == 0
                      ? _buildDashboard()
                      : _buildPlaceholder(),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  // SIDEBAR

  Widget _buildSidebar() {
    return Container(
      width: 250,
      decoration: const BoxDecoration(
        color: AppColors.surface,
        border: Border(
          right: BorderSide(color: AppColors.border),
        ),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(24, 30, 20, 34),
            child: Row(
              children: [
                Container(
                  width: 42,
                  height: 42,
                  decoration: BoxDecoration(
                    color: AppColors.primary,
                    borderRadius: BorderRadius.circular(12),
                  ),
                  child: const Icon(
                    Icons.shield_rounded,
                    color: Color(0xFF061B13),
                    size: 25,
                  ),
                ),
                const SizedBox(width: 12),
                const Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      'AEGISVAULT',
                      style: TextStyle(
                        fontSize: 16,
                        fontWeight: FontWeight.bold,
                        letterSpacing: 1.1,
                        color: AppColors.textPrimary,
                      ),
                    ),
                    SizedBox(height: 3),
                    Text(
                      'PERSONAL FINANCE',
                      style: TextStyle(
                        fontSize: 9,
                        letterSpacing: 1.4,
                        color: AppColors.textSecondary,
                      ),
                    ),
                  ],
                ),
              ],
            ),
          ),

          const Padding(
            padding: EdgeInsets.symmetric(horizontal: 22),
            child: Text(
              'WORKSPACE',
              style: TextStyle(
                color: AppColors.textSecondary,
                fontSize: 10,
                fontWeight: FontWeight.w700,
                letterSpacing: 1.5,
              ),
            ),
          ),

          const SizedBox(height: 14),

          ...List.generate(navigationItems.length, (index) {
            final item = navigationItems[index];
            final isSelected = selectedIndex == index;

            return Padding(
              padding: const EdgeInsets.symmetric(
                horizontal: 12,
                vertical: 3,
              ),
              child: InkWell(
                borderRadius: BorderRadius.circular(10),
                onTap: () {
                  setState(() {
                    selectedIndex = index;
                  });
                },
                child: Container(
                  padding: const EdgeInsets.symmetric(
                    horizontal: 13,
                    vertical: 13,
                  ),
                  decoration: BoxDecoration(
                    color: isSelected
                        ? AppColors.primary.withValues(alpha: 0.12)
                        : Colors.transparent,
                    borderRadius: BorderRadius.circular(10),
                    border: isSelected
                        ? Border.all(
                            color: AppColors.primary.withValues(alpha: 0.2),
                          )
                        : null,
                  ),
                  child: Row(
                    children: [
                      Icon(
                        item.icon,
                        size: 19,
                        color: isSelected
                            ? AppColors.primary
                            : AppColors.textSecondary,
                      ),
                      const SizedBox(width: 13),
                      Expanded(
                        child: Text(
                          item.title,
                          style: TextStyle(
                            fontSize: 12,
                            fontWeight: isSelected
                                ? FontWeight.w600
                                : FontWeight.w500,
                            color: isSelected
                                ? AppColors.primary
                                : AppColors.textSecondary,
                          ),
                        ),
                      ),
                      if (isSelected)
                        Container(
                          width: 5,
                          height: 5,
                          decoration: const BoxDecoration(
                            color: AppColors.primary,
                            shape: BoxShape.circle,
                          ),
                        ),
                    ],
                  ),
                ),
              ),
            );
          }),

          const Spacer(),

          Padding(
            padding: const EdgeInsets.all(14),
            child: Container(
              padding: const EdgeInsets.all(14),
              decoration: BoxDecoration(
                color: AppColors.surfaceLight,
                borderRadius: BorderRadius.circular(12),
                border: Border.all(color: AppColors.border),
              ),
              child: const Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Icon(
                    Icons.lock_outline_rounded,
                    color: AppColors.primary,
                    size: 21,
                  ),
                  SizedBox(height: 10),
                  Text(
                    'Your vault is private',
                    style: TextStyle(
                      color: AppColors.textPrimary,
                      fontWeight: FontWeight.w600,
                      fontSize: 12,
                    ),
                  ),
                  SizedBox(height: 5),
                  Text(
                    'Your financial data stays under your control.',
                    style: TextStyle(
                      color: AppColors.textSecondary,
                      fontSize: 10,
                      height: 1.5,
                    ),
                  ),
                ],
              ),
            ),
          ),

          const Divider(height: 1),

          Padding(
            padding: const EdgeInsets.all(18),
            child: Row(
              children: [
                CircleAvatar(
                  radius: 17,
                  backgroundColor: AppColors.primary.withValues(alpha: 0.15),
                  child: const Text(
                    'V',
                    style: TextStyle(
                      color: AppColors.primary,
                      fontWeight: FontWeight.bold,
                    ),
                  ),
                ),
                const SizedBox(width: 10),
                const Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        'Personal Workspace',
                        style: TextStyle(
                          fontSize: 11,
                          fontWeight: FontWeight.w600,
                          color: AppColors.textPrimary,
                        ),
                      ),
                      SizedBox(height: 3),
                      Text(
                        'Local Account',
                        style: TextStyle(
                          fontSize: 10,
                          color: AppColors.textSecondary,
                        ),
                      ),
                    ],
                  ),
                ),
                const Icon(
                  Icons.settings_outlined,
                  color: AppColors.textSecondary,
                  size: 19,
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  // TOP BAR

  Widget _buildTopBar() {
    return Container(
      height: 76,
      padding: const EdgeInsets.symmetric(horizontal: 30),
      decoration: const BoxDecoration(
        color: AppColors.background,
        border: Border(
          bottom: BorderSide(color: AppColors.border),
        ),
      ),
      child: Row(
        children: [
          Expanded(
            child: Text(
              navigationItems[selectedIndex].title,
              style: const TextStyle(
                fontSize: 17,
                fontWeight: FontWeight.w600,
                color: AppColors.textPrimary,
              ),
            ),
          ),
          Container(
            width: 220,
            height: 38,
            padding: const EdgeInsets.symmetric(horizontal: 12),
            decoration: BoxDecoration(
              color: AppColors.surface,
              borderRadius: BorderRadius.circular(9),
              border: Border.all(color: AppColors.border),
            ),
            child: const Row(
              children: [
                Icon(
                  Icons.search,
                  size: 17,
                  color: AppColors.textSecondary,
                ),
                SizedBox(width: 9),
                Text(
                  'Search anything...',
                  style: TextStyle(
                    color: AppColors.textSecondary,
                    fontSize: 11,
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(width: 18),
          IconButton(
            onPressed: () {},
            icon: const Icon(
              Icons.notifications_none_rounded,
              color: AppColors.textSecondary,
            ),
          ),
          const SizedBox(width: 10),
          const CircleAvatar(
            radius: 17,
            backgroundColor: AppColors.surfaceLight,
            child: Icon(
              Icons.person_outline,
              size: 18,
              color: AppColors.primary,
            ),
          ),
        ],
      ),
    );
  }

  // MAIN DASHBOARD

  Widget _buildDashboard() {
    return LayoutBuilder(
      builder: (context, constraints) {
        final compact = constraints.maxWidth < 950;

        return SingleChildScrollView(
          padding: EdgeInsets.all(compact ? 18 : 30),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              _buildWelcome(),

              const SizedBox(height: 18),

              const BackendStatusCard(),

              const SizedBox(height: 26),

              _buildNetWorthCard(),

              const SizedBox(height: 22),

              _buildSectionTitle('Financial Overview'),

              const SizedBox(height: 14),

              if (compact)
                Column(
                  children: [
                    _buildStatCard(
                      'Total Income',
                      '₹85,000',
                      '+12.5%',
                      Icons.arrow_downward_rounded,
                      AppColors.success,
                    ),
                    const SizedBox(height: 12),
                    _buildStatCard(
                      'Total Expenses',
                      '₹32,450',
                      '+4.2%',
                      Icons.arrow_upward_rounded,
                      AppColors.danger,
                    ),
                    const SizedBox(height: 12),
                    _buildStatCard(
                      'Investments',
                      '₹4,25,000',
                      '+8.7%',
                      Icons.trending_up_rounded,
                      AppColors.info,
                    ),
                  ],
                )
              else
                Row(
                  children: [
                    Expanded(
                      child: _buildStatCard(
                        'Total Income',
                        '₹85,000',
                        '+12.5%',
                        Icons.arrow_downward_rounded,
                        AppColors.success,
                      ),
                    ),
                    const SizedBox(width: 15),
                    Expanded(
                      child: _buildStatCard(
                        'Total Expenses',
                        '₹32,450',
                        '+4.2%',
                        Icons.arrow_upward_rounded,
                        AppColors.danger,
                      ),
                    ),
                    const SizedBox(width: 15),
                    Expanded(
                      child: _buildStatCard(
                        'Investments',
                        '₹4,25,000',
                        '+8.7%',
                        Icons.trending_up_rounded,
                        AppColors.info,
                      ),
                    ),
                  ],
                ),

              const SizedBox(height: 24),

              if (compact)
                Column(
                  children: [
                    _buildAccountsCard(),
                    const SizedBox(height: 18),
                    _buildAllocationCard(),
                  ],
                )
              else
                Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Expanded(
                      flex: 3,
                      child: _buildAccountsCard(),
                    ),
                    const SizedBox(width: 18),
                    Expanded(
                      flex: 2,
                      child: _buildAllocationCard(),
                    ),
                  ],
                ),

              const SizedBox(height: 24),

              _buildTransactionsCard(),

              const SizedBox(height: 30),

              const Center(
                child: Text(
                  'AEGISVAULT  •  SAMPLE DASHBOARD DATA',
                  style: TextStyle(
                    fontSize: 9,
                    letterSpacing: 1.5,
                    color: AppColors.textSecondary,
                  ),
                ),
              ),
            ],
          ),
        );
      },
    );
  }

  Widget _buildWelcome() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Text(
          'YOUR FINANCIAL COMMAND CENTER',
          style: TextStyle(
            fontSize: 10,
            letterSpacing: 1.6,
            color: AppColors.primary,
            fontWeight: FontWeight.w700,
          ),
        ),
        const SizedBox(height: 9),
        Text(
          'Good morning, Vedang',
          style: Theme.of(context).textTheme.headlineMedium,
        ),
        const SizedBox(height: 6),
        const Text(
          'Here is your complete financial picture.',
          style: TextStyle(
            color: AppColors.textSecondary,
            fontSize: 13,
          ),
        ),
      ],
    );
  }

  // NET WORTH

  Widget _buildNetWorthCard() {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(27),
      decoration: BoxDecoration(
        gradient: const LinearGradient(
          colors: [
            Color(0xFF143C30),
            Color(0xFF102720),
            Color(0xFF131C23),
          ],
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
        ),
        borderRadius: BorderRadius.circular(18),
        border: Border.all(
          color: AppColors.primary.withValues(alpha: 0.3),
        ),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Row(
            children: [
              Icon(
                Icons.account_balance_outlined,
                color: AppColors.primaryLight,
                size: 19,
              ),
              SizedBox(width: 9),
              Text(
                'TOTAL NET WORTH',
                style: TextStyle(
                  color: Color(0xFFB2C8BE),
                  fontSize: 11,
                  fontWeight: FontWeight.w600,
                  letterSpacing: 1.3,
                ),
              ),
              Spacer(),
              Text(
                'SAMPLE DATA',
                style: TextStyle(
                  color: AppColors.primaryLight,
                  fontSize: 9,
                  letterSpacing: 1,
                ),
              ),
            ],
          ),
          const SizedBox(height: 17),
          const Text(
            '₹ 12,45,680.00',
            style: TextStyle(
              color: Colors.white,
              fontSize: 36,
              fontWeight: FontWeight.bold,
              letterSpacing: -1,
            ),
          ),
          const SizedBox(height: 12),
          const Row(
            children: [
              Icon(
                Icons.trending_up,
                color: AppColors.primaryLight,
                size: 17,
              ),
              SizedBox(width: 6),
              Text(
                '+8.4%',
                style: TextStyle(
                  color: AppColors.primaryLight,
                  fontWeight: FontWeight.bold,
                  fontSize: 13,
                ),
              ),
              SizedBox(width: 7),
              Text(
                'compared to last month',
                style: TextStyle(
                  color: Color(0xFFB2C8BE),
                  fontSize: 12,
                ),
              ),
            ],
          ),
          const SizedBox(height: 24),
          const Divider(color: Color(0x3348DDA2)),
          const SizedBox(height: 15),
          const Wrap(
            spacing: 45,
            runSpacing: 15,
            children: [
              _NetWorthDetail(
                title: 'TOTAL ASSETS',
                value: '₹15,20,000',
              ),
              _NetWorthDetail(
                title: 'TOTAL LIABILITIES',
                value: '₹2,74,320',
              ),
              _NetWorthDetail(
                title: 'MONTHLY SAVINGS',
                value: '₹52,550',
              ),
            ],
          ),
        ],
      ),
    );
  }

  // SECTION TITLE

  Widget _buildSectionTitle(String title) {
    return Text(
      title,
      style: const TextStyle(
        color: AppColors.textPrimary,
        fontSize: 16,
        fontWeight: FontWeight.w600,
      ),
    );
  }

  // FINANCIAL STAT CARDS

  Widget _buildStatCard(
    String title,
    String value,
    String percentage,
    IconData icon,
    Color color,
  ) {
    return Container(
      padding: const EdgeInsets.all(19),
      decoration: BoxDecoration(
        color: AppColors.surface,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: AppColors.border),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Expanded(
                child: Text(
                  title,
                  style: const TextStyle(
                    fontSize: 12,
                    color: AppColors.textSecondary,
                  ),
                ),
              ),
              Icon(icon, color: color, size: 19),
            ],
          ),
          const SizedBox(height: 15),
          Text(
            value,
            style: const TextStyle(
              fontSize: 23,
              fontWeight: FontWeight.bold,
              color: AppColors.textPrimary,
            ),
          ),
          const SizedBox(height: 9),
          Text(
            '$percentage this month',
            style: TextStyle(
              fontSize: 11,
              color: color,
              fontWeight: FontWeight.w600,
            ),
          ),
        ],
      ),
    );
  }

  // ACCOUNTS

  Widget _buildAccountsCard() {
    return Container(
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        color: AppColors.surface,
        borderRadius: BorderRadius.circular(15),
        border: Border.all(color: AppColors.border),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Row(
            children: [
              Expanded(
                child: Text(
                  'My Accounts',
                  style: TextStyle(
                    fontSize: 15,
                    fontWeight: FontWeight.w600,
                    color: AppColors.textPrimary,
                  ),
                ),
              ),
              Text(
                'VIEW ALL',
                style: TextStyle(
                  color: AppColors.primary,
                  fontSize: 10,
                  fontWeight: FontWeight.w700,
                ),
              ),
            ],
          ),
          const SizedBox(height: 19),
          const _AccountItem(
            icon: Icons.account_balance,
            title: 'HDFC Bank',
            subtitle: 'Savings Account',
            balance: '₹2,45,000',
          ),
          const Divider(height: 27),
          const _AccountItem(
            icon: Icons.account_balance,
            title: 'SBI Bank',
            subtitle: 'Savings Account',
            balance: '₹1,25,680',
          ),
          const Divider(height: 27),
          const _AccountItem(
            icon: Icons.payments_outlined,
            title: 'Cash',
            subtitle: 'Physical Wallet',
            balance: '₹15,000',
          ),
        ],
      ),
    );
  }

  // INVESTMENT ALLOCATION

  Widget _buildAllocationCard() {
    final allocations = [
      _Allocation('Stocks', '₹1,80,000', 0.42, AppColors.primary),
      _Allocation('Mutual Funds', '₹1,20,000', 0.28, AppColors.info),
      _Allocation('Gold', '₹75,000', 0.18, AppColors.warning),
      _Allocation('Fixed Deposits', '₹50,000', 0.12, Colors.purpleAccent),
    ];

    return Container(
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        color: AppColors.surface,
        borderRadius: BorderRadius.circular(15),
        border: Border.all(color: AppColors.border),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Text(
            'Investment Allocation',
            style: TextStyle(
              fontSize: 15,
              fontWeight: FontWeight.w600,
              color: AppColors.textPrimary,
            ),
          ),
          const SizedBox(height: 8),
          const Text(
            'Portfolio distribution',
            style: TextStyle(
              color: AppColors.textSecondary,
              fontSize: 11,
            ),
          ),
          const SizedBox(height: 20),
          ClipRRect(
            borderRadius: BorderRadius.circular(10),
            child: Row(
              children: allocations.map((item) {
                return Expanded(
                  flex: (item.ratio * 100).round(),
                  child: Container(
                    height: 11,
                    color: item.color,
                  ),
                );
              }).toList(),
            ),
          ),
          const SizedBox(height: 20),
          ...allocations.map(
            (item) => Padding(
              padding: const EdgeInsets.only(bottom: 15),
              child: Row(
                children: [
                  Container(
                    width: 8,
                    height: 8,
                    decoration: BoxDecoration(
                      color: item.color,
                      shape: BoxShape.circle,
                    ),
                  ),
                  const SizedBox(width: 9),
                  Expanded(
                    child: Text(
                      item.name,
                      style: const TextStyle(
                        color: AppColors.textSecondary,
                        fontSize: 11,
                      ),
                    ),
                  ),
                  Text(
                    item.value,
                    style: const TextStyle(
                      color: AppColors.textPrimary,
                      fontSize: 11,
                      fontWeight: FontWeight.w600,
                    ),
                  ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }

  // RECENT TRANSACTIONS

  Widget _buildTransactionsCard() {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        color: AppColors.surface,
        borderRadius: BorderRadius.circular(15),
        border: Border.all(color: AppColors.border),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Row(
            children: [
              Expanded(
                child: Text(
                  'Recent Transactions',
                  style: TextStyle(
                    fontSize: 15,
                    fontWeight: FontWeight.w600,
                    color: AppColors.textPrimary,
                  ),
                ),
              ),
              Text(
                'VIEW ALL',
                style: TextStyle(
                  color: AppColors.primary,
                  fontSize: 10,
                  fontWeight: FontWeight.w700,
                ),
              ),
            ],
          ),
          const SizedBox(height: 20),
          const _TransactionItem(
            title: 'Monthly Salary',
            category: 'Income · Bank Transfer',
            date: '08 Nov 2026',
            amount: '+₹85,000',
            isIncome: true,
            icon: Icons.account_balance_wallet_outlined,
          ),
          const Divider(height: 25),
          const _TransactionItem(
            title: 'Rent Payment',
            category: 'Housing · Monthly Expense',
            date: '06 Nov 2026',
            amount: '-₹15,000',
            isIncome: false,
            icon: Icons.home_outlined,
          ),
          const Divider(height: 25),
          const _TransactionItem(
            title: 'Mutual Fund SIP',
            category: 'Investment · SIP',
            date: '05 Nov 2026',
            amount: '-₹5,000',
            isIncome: false,
            icon: Icons.trending_up_rounded,
          ),
        ],
      ),
    );
  }

  Widget _buildPlaceholder() {
    return Center(
      child: Column(
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          const Icon(
            Icons.construction_rounded,
            size: 42,
            color: AppColors.primary,
          ),
          const SizedBox(height: 16),
          Text(
            navigationItems[selectedIndex].title,
            style: const TextStyle(
              fontSize: 22,
              fontWeight: FontWeight.bold,
              color: AppColors.textPrimary,
            ),
          ),
          const SizedBox(height: 8),
          const Text(
            'This module will be developed in an upcoming task.',
            style: TextStyle(
              color: AppColors.textSecondary,
              fontSize: 13,
            ),
          ),
        ],
      ),
    );
  }
}

// SUPPORTING WIDGETS

class _NavItem {
  final String title;
  final IconData icon;

  _NavItem(this.title, this.icon);
}

class _NetWorthDetail extends StatelessWidget {
  final String title;
  final String value;

  const _NetWorthDetail({
    required this.title,
    required this.value,
  });

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          title,
          style: const TextStyle(
            fontSize: 9,
            color: Color(0xFFB2C8BE),
            letterSpacing: 1,
          ),
        ),
        const SizedBox(height: 6),
        Text(
          value,
          style: const TextStyle(
            fontSize: 13,
            color: Colors.white,
            fontWeight: FontWeight.w600,
          ),
        ),
      ],
    );
  }
}

class _AccountItem extends StatelessWidget {
  final IconData icon;
  final String title;
  final String subtitle;
  final String balance;

  const _AccountItem({
    required this.icon,
    required this.title,
    required this.subtitle,
    required this.balance,
  });

  @override
  Widget build(BuildContext context) {
    return Row(
      children: [
        Container(
          width: 38,
          height: 38,
          decoration: BoxDecoration(
            color: AppColors.surfaceLight,
            borderRadius: BorderRadius.circular(10),
          ),
          child: Icon(
            icon,
            color: AppColors.primary,
            size: 19,
          ),
        ),
        const SizedBox(width: 12),
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                title,
                style: const TextStyle(
                  color: AppColors.textPrimary,
                  fontSize: 12,
                  fontWeight: FontWeight.w600,
                ),
              ),
              const SizedBox(height: 4),
              Text(
                subtitle,
                style: const TextStyle(
                  color: AppColors.textSecondary,
                  fontSize: 10,
                ),
              ),
            ],
          ),
        ),
        Text(
          balance,
          style: const TextStyle(
            color: AppColors.textPrimary,
            fontSize: 12,
            fontWeight: FontWeight.w600,
          ),
        ),
      ],
    );
  }
}

class _Allocation {
  final String name;
  final String value;
  final double ratio;
  final Color color;

  _Allocation(this.name, this.value, this.ratio, this.color);
}

class _TransactionItem extends StatelessWidget {
  final String title;
  final String category;
  final String date;
  final String amount;
  final bool isIncome;
  final IconData icon;

  const _TransactionItem({
    required this.title,
    required this.category,
    required this.date,
    required this.amount,
    required this.isIncome,
    required this.icon,
  });

  @override
  Widget build(BuildContext context) {
    final color = isIncome ? AppColors.success : AppColors.danger;

    return Row(
      children: [
        Container(
          width: 39,
          height: 39,
          decoration: BoxDecoration(
            color: AppColors.surfaceLight,
            borderRadius: BorderRadius.circular(10),
          ),
          child: Icon(
            icon,
            color: AppColors.textSecondary,
            size: 19,
          ),
        ),
        const SizedBox(width: 12),
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                title,
                style: const TextStyle(
                  color: AppColors.textPrimary,
                  fontSize: 12,
                  fontWeight: FontWeight.w600,
                ),
              ),
              const SizedBox(height: 4),
              Text(
                '$category · $date',
                style: const TextStyle(
                  color: AppColors.textSecondary,
                  fontSize: 10,
                ),
              ),
            ],
          ),
        ),
        Text(
          amount,
          style: TextStyle(
            color: color,
            fontSize: 12,
            fontWeight: FontWeight.w700,
          ),
        ),
      ],
    );
  }
}
