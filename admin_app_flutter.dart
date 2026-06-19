import 'package:flutter/material.dart';

void main() {
  runApp(const MilkFlowAdminApp());
}

class MilkFlowAdminApp extends StatelessWidget {
  const MilkFlowAdminApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      debugShowCheckedModeBanner: false,
      title: 'MilkFlow Admin',
      theme: ThemeData(
        useMaterial3: true,
        fontFamily: 'Roboto',
        scaffoldBackgroundColor: AppColors.cream,
        colorScheme: ColorScheme.fromSeed(
          seedColor: AppColors.gold,
          primary: AppColors.gold,
          secondary: AppColors.green,
          surface: AppColors.milkWhite,
        ),
      ),
      home: const AdminShell(),
    );
  }
}

class AppColors {
  static const cream = Color(0xFFFFF8EE);
  static const milkWhite = Color(0xFFFEFCF8);
  static const gold = Color(0xFFD4A017);
  static const goldLight = Color(0xFFF2C94C);
  static const brown = Color(0xFF6B3D2E);
  static const brownDark = Color(0xFF3D1A0F);
  static const green = Color(0xFF2D6A4F);
  static const greenLight = Color(0xFF52B788);
  static const blue = Color(0xFF1A4A7A);
  static const blueLight = Color(0xFF4A90D9);
  static const red = Color(0xFFC0392B);
  static const redLight = Color(0xFFE74C3C);
  static const gray = Color(0xFF8A8A8A);
  static const grayLight = Color(0xFFF0EDE8);
}

enum AdminSection {
  dashboard,
  farmers,
  delivery,
  payments,
  collection,
  orders,
  reports,
}

class AdminShell extends StatefulWidget {
  const AdminShell({super.key});

  @override
  State<AdminShell> createState() => _AdminShellState();
}

class _AdminShellState extends State<AdminShell> {
  AdminSection section = AdminSection.dashboard;

  final customerPrices = <String, int>{'Cow': 30, 'Buffalo': 40, 'Mixed': 35};
  final farmerPrices = <String, int>{'Cow': 30, 'Buffalo': 40, 'Mixed': 35};

  final farmers = <Farmer>[
    Farmer('FM-001', 'Ramesh Patel', 'Anand', 8, 42, 'approved'),
    Farmer('FM-002', 'Suresh Yadav', 'Nadiad', 6, 35, 'pending'),
    Farmer('FM-003', 'Mahesh Kumar', 'Borsad', 9, 44, 'approved'),
    Farmer('FM-004', 'Bharat Mehta', 'Kheda', 5, 28, 'rejected'),
  ];

  final deliveryBoys = <DeliveryBoy>[
    DeliveryBoy('DB-101', 'Vikram Singh', '+91 98765 43210', 'XXXX XXXX 2271'),
    DeliveryBoy('DB-102', 'Imran Khan', '+91 99887 76655', 'XXXX XXXX 9821'),
  ];

  @override
  Widget build(BuildContext context) {
    final wide = MediaQuery.sizeOf(context).width >= 900;

    return Scaffold(
      drawer: wide ? null : Drawer(child: AdminSidebar(section: section, onSelect: selectSection)),
      body: Row(
        children: [
          if (wide)
            SizedBox(
              width: 270,
              child: AdminSidebar(section: section, onSelect: selectSection),
            ),
          Expanded(
            child: Column(
              children: [
                AdminTopbar(title: sectionTitle(section)),
                Expanded(
                  child: SingleChildScrollView(
                    padding: const EdgeInsets.all(24),
                    child: contentForSection(),
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  void selectSection(AdminSection next) {
    setState(() => section = next);
    if (Scaffold.maybeOf(context)?.hasDrawer ?? false) {
      Navigator.maybePop(context);
    }
  }

  String sectionTitle(AdminSection section) {
    return switch (section) {
      AdminSection.dashboard => 'Dashboard',
      AdminSection.farmers => 'Manage Farmers',
      AdminSection.delivery => 'Delivery Boys',
      AdminSection.payments => 'Payment Setup',
      AdminSection.collection => 'Record & Price',
      AdminSection.orders => 'Orders',
      AdminSection.reports => 'Reports',
    };
  }

  Widget contentForSection() {
    return switch (section) {
      AdminSection.dashboard => AdminDashboard(onOpen: selectSection),
      AdminSection.farmers => FarmersPage(farmers: farmers, onChanged: () => setState(() {})),
      AdminSection.delivery => DeliveryPage(deliveryBoys: deliveryBoys, onChanged: () => setState(() {})),
      AdminSection.payments => const PaymentsPage(),
      AdminSection.collection => CollectionPricePage(
          customerPrices: customerPrices,
          farmerPrices: farmerPrices,
          onSave: (customer, farmer) => setState(() {
            customerPrices
              ..clear()
              ..addAll(customer);
            farmerPrices
              ..clear()
              ..addAll(farmer);
          }),
        ),
      AdminSection.orders => const OrdersPage(),
      AdminSection.reports => const ReportsPage(),
    };
  }
}

class AdminSidebar extends StatelessWidget {
  const AdminSidebar({super.key, required this.section, required this.onSelect});

  final AdminSection section;
  final ValueChanged<AdminSection> onSelect;

  @override
  Widget build(BuildContext context) {
    final items = [
      NavItem(AdminSection.dashboard, Icons.dashboard_rounded, 'Dashboard'),
      NavItem(AdminSection.farmers, Icons.groups_rounded, 'Farmers'),
      NavItem(AdminSection.delivery, Icons.delivery_dining_rounded, 'Delivery Boys'),
      NavItem(AdminSection.payments, Icons.credit_card_rounded, 'Payments'),
      NavItem(AdminSection.collection, Icons.water_drop_rounded, 'Collection & Price'),
      NavItem(AdminSection.orders, Icons.inventory_2_rounded, 'Orders'),
      NavItem(AdminSection.reports, Icons.bar_chart_rounded, 'Reports'),
    ];

    return Container(
      color: AppColors.brownDark,
      child: SafeArea(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Padding(
              padding: EdgeInsets.fromLTRB(24, 24, 24, 18),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text.rich(
                    TextSpan(
                      text: 'Milk',
                      children: [TextSpan(text: 'Flow', style: TextStyle(color: AppColors.goldLight))],
                    ),
                    style: TextStyle(color: AppColors.cream, fontSize: 28, fontWeight: FontWeight.w900),
                  ),
                  SizedBox(height: 8),
                  Chip(
                    visualDensity: VisualDensity.compact,
                    label: Text('ADMIN PANEL'),
                    labelStyle: TextStyle(color: AppColors.goldLight, fontSize: 11, letterSpacing: 1.2),
                    backgroundColor: Color(0x332D6A4F),
                    side: BorderSide(color: Color(0x33D4A017)),
                  ),
                ],
              ),
            ),
            const Divider(color: Color(0x22D4A017), height: 1),
            const Padding(
              padding: EdgeInsets.fromLTRB(24, 22, 24, 8),
              child: Text('MAIN MENU', style: TextStyle(color: Color(0x66FFF8EE), fontSize: 11, letterSpacing: 1.8)),
            ),
            Expanded(
              child: ListView(
                padding: const EdgeInsets.symmetric(horizontal: 12),
                children: items.map((item) {
                  final selected = item.section == section;
                  return Padding(
                    padding: const EdgeInsets.only(bottom: 4),
                    child: ListTile(
                      selected: selected,
                      selectedTileColor: AppColors.gold,
                      tileColor: Colors.transparent,
                      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
                      leading: Icon(item.icon, color: selected ? AppColors.brownDark : const Color(0xAAFFF8EE)),
                      title: Text(
                        item.label,
                        style: TextStyle(
                          color: selected ? AppColors.brownDark : const Color(0xAAFFF8EE),
                          fontWeight: selected ? FontWeight.w800 : FontWeight.w500,
                        ),
                      ),
                      onTap: () => onSelect(item.section),
                    ),
                  );
                }).toList(),
              ),
            ),
            const Divider(color: Color(0x22D4A017), height: 1),
            const Padding(
              padding: EdgeInsets.all(16),
              child: Row(
                children: [
                  CircleAvatar(
                    backgroundColor: AppColors.gold,
                    foregroundColor: AppColors.brownDark,
                    child: Text('A', style: TextStyle(fontWeight: FontWeight.w900)),
                  ),
                  SizedBox(width: 12),
                  Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text('Admin User', style: TextStyle(color: AppColors.cream, fontWeight: FontWeight.w700)),
                      Text('System Administrator', style: TextStyle(color: AppColors.gray, fontSize: 12)),
                    ],
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class AdminTopbar extends StatelessWidget {
  const AdminTopbar({super.key, required this.title});

  final String title;

  @override
  Widget build(BuildContext context) {
    final canOpenDrawer = Scaffold.maybeOf(context)?.hasDrawer ?? false;
    return Container(
      height: 74,
      padding: const EdgeInsets.symmetric(horizontal: 24),
      decoration: const BoxDecoration(
        color: AppColors.milkWhite,
        border: Border(bottom: BorderSide(color: Color(0x1A6B3D2E))),
      ),
      child: Row(
        children: [
          if (canOpenDrawer)
            IconButton(
              onPressed: () => Scaffold.of(context).openDrawer(),
              icon: const Icon(Icons.menu_rounded),
            ),
          Text(title, style: const TextStyle(fontSize: 25, fontWeight: FontWeight.w900, color: AppColors.brownDark)),
          const Spacer(),
          Text(
            MaterialLocalizations.of(context).formatShortDate(DateTime.now()),
            style: const TextStyle(color: AppColors.gray, fontWeight: FontWeight.w600),
          ),
          const SizedBox(width: 12),
          IconButton.filledTonal(
            onPressed: () => ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('3 new notifications'))),
            icon: Stack(
              clipBehavior: Clip.none,
              children: const [
                Icon(Icons.notifications_rounded),
                Positioned(
                  top: -2,
                  right: -2,
                  child: CircleAvatar(radius: 4, backgroundColor: AppColors.redLight),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

class AdminDashboard extends StatelessWidget {
  const AdminDashboard({super.key, required this.onOpen});

  final ValueChanged<AdminSection> onOpen;

  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        ResponsiveGrid(
          minTileWidth: 220,
          children: const [
            StatCard(icon: Icons.groups_rounded, value: '48', label: 'Active Farmers', change: '+3 this week', color: AppColors.gold),
            StatCard(icon: Icons.water_drop_rounded, value: '1,840 L', label: "Today's Total Collection", change: '+5% vs yesterday', color: AppColors.green),
            StatCard(icon: Icons.wallet_rounded, value: '₹2.6L', label: 'Collected from Customers', change: '+12% this month', color: AppColors.blue),
            StatCard(icon: Icons.payments_rounded, value: '₹1.9L', label: 'Paid to Farmers', change: '+8% this month', color: AppColors.red),
            StatCard(icon: Icons.shopping_cart_rounded, value: '127', label: 'Pending Orders', change: '12 urgent', color: AppColors.blue),
            StatCard(icon: Icons.currency_rupee_rounded, value: '₹2.4L', label: 'Monthly Revenue', change: '+18% this month', color: AppColors.red),
          ],
        ),
        const SizedBox(height: 20),
        LayoutBuilder(builder: (context, constraints) {
          final wide = constraints.maxWidth >= 850;
          return Flex(
            direction: wide ? Axis.horizontal : Axis.vertical,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              ExpandedIf(
                enabled: wide,
                flex: 3,
                child: const AppCard(
                  title: 'Collection Overview',
                  trailing: StatusBadge(text: 'Live', color: AppColors.green),
                  child: SizedBox(height: 190, child: BarChart(values: [480, 520, 490, 610, 450, 580, 540], color: AppColors.green)),
                ),
              ),
              SizedBox(width: wide ? 20 : 0, height: wide ? 0 : 20),
              ExpandedIf(
                enabled: wide,
                flex: 2,
                child: AppCard(
                  title: 'Pending Tasks',
                  child: Column(
                    children: [
                      TaskTile('Farmer Approvals', '5 pending', Icons.groups_rounded, AppColors.gold, () => onOpen(AdminSection.farmers)),
                      TaskTile('Payments Due', '₹18,200', Icons.credit_card_rounded, AppColors.red, () => onOpen(AdminSection.payments)),
                      TaskTile('New Orders', '23 new', Icons.inventory_2_rounded, AppColors.blue, () => onOpen(AdminSection.orders)),
                      TaskTile('Active Deliveries', '8 routes', Icons.delivery_dining_rounded, AppColors.green, () => onOpen(AdminSection.delivery)),
                    ],
                  ),
                ),
              ),
            ],
          );
        }),
      ],
    );
  }
}

class FarmersPage extends StatefulWidget {
  const FarmersPage({super.key, required this.farmers, required this.onChanged});

  final List<Farmer> farmers;
  final VoidCallback onChanged;

  @override
  State<FarmersPage> createState() => _FarmersPageState();
}

class _FarmersPageState extends State<FarmersPage> {
  String filter = 'all';

  @override
  Widget build(BuildContext context) {
    final rows = filter == 'all' ? widget.farmers : widget.farmers.where((f) => f.status == filter).toList();

    return AppCard(
      title: 'Farmer Management',
      subtitle: 'Approve, reject, and review farmer details.',
      trailing: FilledButton.icon(
        onPressed: addFarmerDialog,
        icon: const Icon(Icons.add_rounded),
        label: const Text('Add Farmer'),
      ),
      child: Column(
        children: [
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: ['all', 'pending', 'approved', 'rejected'].map((item) {
              final count = item == 'all' ? widget.farmers.length : widget.farmers.where((f) => f.status == item).length;
              return ChoiceChip(
                selected: filter == item,
                label: Text('${titleCase(item)} ($count)'),
                selectedColor: AppColors.gold,
                onSelected: (_) => setState(() => filter = item),
              );
            }).toList(),
          ),
          const SizedBox(height: 18),
          DataTableCard(
            columns: const ['Farmer ID', 'Name', 'Village', 'Cows', 'Avg L/Day', 'Status', 'Actions'],
            rows: rows.map((farmer) {
              return [
                farmer.id,
                farmer.name,
                farmer.village,
                '${farmer.cows}',
                '${farmer.avgLiters} L',
                BadgeText(text: titleCase(farmer.status), color: statusColor(farmer.status)),
                Wrap(
                  spacing: 6,
                  children: [
                    IconButton.filledTonal(
                      tooltip: 'Approve',
                      onPressed: farmer.status == 'approved' ? null : () => setStatus(farmer, 'approved'),
                      icon: const Icon(Icons.check_rounded),
                    ),
                    IconButton.filledTonal(
                      tooltip: 'Reject',
                      onPressed: farmer.status == 'rejected' ? null : () => setStatus(farmer, 'rejected'),
                      icon: const Icon(Icons.close_rounded),
                    ),
                  ],
                ),
              ];
            }).toList(),
          ),
        ],
      ),
    );
  }

  void setStatus(Farmer farmer, String status) {
    setState(() => farmer.status = status);
    widget.onChanged();
  }

  Future<void> addFarmerDialog() async {
    final name = TextEditingController();
    final village = TextEditingController();
    final cows = TextEditingController();

    final saved = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Add New Farmer'),
        content: SizedBox(
          width: 420,
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              TextField(controller: name, decoration: const InputDecoration(labelText: 'Farmer name')),
              TextField(controller: village, decoration: const InputDecoration(labelText: 'Village')),
              TextField(controller: cows, keyboardType: TextInputType.number, decoration: const InputDecoration(labelText: 'No. of animals')),
            ],
          ),
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(context, false), child: const Text('Cancel')),
          FilledButton(onPressed: () => Navigator.pop(context, true), child: const Text('Add Farmer')),
        ],
      ),
    );

    if (saved != true || name.text.trim().isEmpty) return;
    setState(() {
      widget.farmers.add(Farmer('FM-${(widget.farmers.length + 1).toString().padLeft(3, '0')}', name.text.trim(), village.text.trim(), int.tryParse(cows.text) ?? 0, 0, 'pending'));
    });
    widget.onChanged();
  }
}

class DeliveryPage extends StatefulWidget {
  const DeliveryPage({super.key, required this.deliveryBoys, required this.onChanged});

  final List<DeliveryBoy> deliveryBoys;
  final VoidCallback onChanged;

  @override
  State<DeliveryPage> createState() => _DeliveryPageState();
}

class _DeliveryPageState extends State<DeliveryPage> {
  final name = TextEditingController();
  final id = TextEditingController();
  final phone = TextEditingController();
  final aadhaar = TextEditingController();

  @override
  Widget build(BuildContext context) {
    return LayoutBuilder(builder: (context, constraints) {
      final wide = constraints.maxWidth >= 900;
      return Flex(
        direction: wide ? Axis.horizontal : Axis.vertical,
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          ExpandedIf(
            enabled: wide,
            child: AppCard(
              title: 'Delivery Boy Details',
              subtitle: 'Add delivery boys with ID, phone, and Aadhaar details.',
              child: Column(
                children: [
                  TextField(controller: name, decoration: const InputDecoration(labelText: 'Full Name', prefixIcon: Icon(Icons.person_rounded))),
                  const SizedBox(height: 12),
                  TextField(controller: id, decoration: const InputDecoration(labelText: 'Delivery Boy ID', prefixIcon: Icon(Icons.badge_rounded))),
                  const SizedBox(height: 12),
                  TextField(controller: phone, decoration: const InputDecoration(labelText: 'Phone Number', prefixIcon: Icon(Icons.phone_rounded))),
                  const SizedBox(height: 12),
                  TextField(controller: aadhaar, decoration: const InputDecoration(labelText: 'Aadhaar / Adharcard', prefixIcon: Icon(Icons.credit_card_rounded))),
                  const SizedBox(height: 18),
                  SizedBox(
                    width: double.infinity,
                    child: FilledButton.icon(onPressed: addDeliveryBoy, icon: const Icon(Icons.person_add_rounded), label: const Text('Add Delivery Boy')),
                  ),
                ],
              ),
            ),
          ),
          SizedBox(width: wide ? 20 : 0, height: wide ? 0 : 20),
          ExpandedIf(
            enabled: wide,
            child: AppCard(
              title: 'Delivery Boy List',
              subtitle: 'All delivery boys currently saved in the admin dashboard.',
              child: DataTableCard(
                columns: const ['ID', 'Name', 'Phone', 'Aadhaar'],
                rows: widget.deliveryBoys.map((boy) => [boy.id, boy.name, boy.phone, boy.aadhaar]).toList(),
              ),
            ),
          ),
        ],
      );
    });
  }

  void addDeliveryBoy() {
    if (name.text.trim().isEmpty || id.text.trim().isEmpty || phone.text.trim().isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Please enter name, ID, and phone number.')));
      return;
    }
    setState(() {
      widget.deliveryBoys.add(DeliveryBoy(id.text.trim(), name.text.trim(), phone.text.trim(), aadhaar.text.trim().isEmpty ? '-' : aadhaar.text.trim()));
      name.clear();
      id.clear();
      phone.clear();
      aadhaar.clear();
    });
    widget.onChanged();
  }
}

class PaymentsPage extends StatelessWidget {
  const PaymentsPage({super.key});

  @override
  Widget build(BuildContext context) {
    return AppCard(
      title: 'Payment Setup',
      subtitle: 'Configure bank details, UPI options, and customer payment methods.',
      child: ResponsiveGrid(
        minTileWidth: 260,
        children: const [
          FeaturePanel(icon: Icons.lock_rounded, title: 'Secure Payment Config', text: 'Manage verified payment destinations, UPI setup, and admin controls.', color: AppColors.gold),
          FeaturePanel(icon: Icons.analytics_rounded, title: 'Payment Dashboard', text: 'Review transaction activity, security checks, and payment status.', color: AppColors.blue),
          FeaturePanel(icon: Icons.bolt_rounded, title: 'Quick Access', text: 'Keep payment methods ready for customer online orders.', color: AppColors.green),
        ],
      ),
    );
  }
}

class CollectionPricePage extends StatefulWidget {
  const CollectionPricePage({super.key, required this.customerPrices, required this.farmerPrices, required this.onSave});

  final Map<String, int> customerPrices;
  final Map<String, int> farmerPrices;
  final void Function(Map<String, int> customer, Map<String, int> farmer) onSave;

  @override
  State<CollectionPricePage> createState() => _CollectionPricePageState();
}

class _CollectionPricePageState extends State<CollectionPricePage> {
  late final customerCow = TextEditingController(text: '${widget.customerPrices['Cow']}');
  late final customerBuffalo = TextEditingController(text: '${widget.customerPrices['Buffalo']}');
  late final customerMixed = TextEditingController(text: '${widget.customerPrices['Mixed']}');
  late final farmerCow = TextEditingController(text: '${widget.farmerPrices['Cow']}');
  late final farmerBuffalo = TextEditingController(text: '${widget.farmerPrices['Buffalo']}');
  late final farmerMixed = TextEditingController(text: '${widget.farmerPrices['Mixed']}');

  @override
  Widget build(BuildContext context) {
    return LayoutBuilder(builder: (context, constraints) {
      final wide = constraints.maxWidth >= 900;
      return Flex(
        direction: wide ? Axis.horizontal : Axis.vertical,
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          ExpandedIf(
            enabled: wide,
            child: AppCard(
              title: 'Record Collection',
              child: Column(
                children: [
                  const TextField(decoration: InputDecoration(labelText: 'Select Farmer', prefixIcon: Icon(Icons.person_rounded))),
                  const SizedBox(height: 12),
                  Row(
                    children: const [
                      Expanded(child: TextField(decoration: InputDecoration(labelText: 'Quantity (L)', prefixIcon: Icon(Icons.water_drop_rounded)))),
                      SizedBox(width: 12),
                      Expanded(child: TextField(decoration: InputDecoration(labelText: 'Fat %', prefixIcon: Icon(Icons.science_rounded)))),
                    ],
                  ),
                  const SizedBox(height: 18),
                  SizedBox(width: double.infinity, child: FilledButton.icon(onPressed: () {}, icon: const Icon(Icons.save_rounded), label: const Text('Record Collection'))),
                ],
              ),
            ),
          ),
          SizedBox(width: wide ? 20 : 0, height: wide ? 0 : 20),
          ExpandedIf(
            enabled: wide,
            child: AppCard(
              title: 'Set Milk Price',
              subtitle: 'Customer sale prices and farmer payout prices.',
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  PricePreview(customer: currentCustomerPrices, farmer: currentFarmerPrices),
                  const SizedBox(height: 18),
                  const SectionLabel('Customer Sale Prices'),
                  PriceFields(cow: customerCow, buffalo: customerBuffalo, mixed: customerMixed),
                  const SizedBox(height: 14),
                  const SectionLabel('Farmer Payout Prices'),
                  PriceFields(cow: farmerCow, buffalo: farmerBuffalo, mixed: farmerMixed),
                  const SizedBox(height: 18),
                  SizedBox(width: double.infinity, child: FilledButton.icon(onPressed: save, icon: const Icon(Icons.sell_rounded), label: const Text('Update Prices'))),
                ],
              ),
            ),
          ),
        ],
      );
    });
  }

  Map<String, int> get currentCustomerPrices => {
        'Cow': int.tryParse(customerCow.text) ?? 0,
        'Buffalo': int.tryParse(customerBuffalo.text) ?? 0,
        'Mixed': int.tryParse(customerMixed.text) ?? 0,
      };

  Map<String, int> get currentFarmerPrices => {
        'Cow': int.tryParse(farmerCow.text) ?? 0,
        'Buffalo': int.tryParse(farmerBuffalo.text) ?? 0,
        'Mixed': int.tryParse(farmerMixed.text) ?? 0,
      };

  void save() {
    widget.onSave(currentCustomerPrices, currentFarmerPrices);
    ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Milk prices updated and saved successfully')));
  }
}

class OrdersPage extends StatelessWidget {
  const OrdersPage({super.key});

  @override
  Widget build(BuildContext context) {
    final orders = [
      ['#ORD-2041', 'Amit Shah', 'Cow Milk 5L', '₹200', 'Sector 4, Anand', 'Pending'],
      ['#ORD-2040', 'Priya Joshi', 'Buffalo Milk 2L', '₹100', 'Gandhi Nagar, Nadiad', 'Out for Delivery'],
      ['#ORD-2039', 'Rahul Verma', 'Mix Pack 10L', '₹380', 'Lal Bungalow, Anand', 'Delivered'],
      ['#ORD-2038', 'Sunita Patel', 'Cow Milk 10L', '₹400', 'Station Road, Kheda', 'Pending'],
    ];

    return AppCard(
      title: 'Order Management',
      trailing: DropdownButton<String>(
        value: 'All Status',
        items: const ['All Status', 'Pending', 'Processing', 'Delivered'].map((item) => DropdownMenuItem(value: item, child: Text(item))).toList(),
        onChanged: (_) {},
      ),
      child: DataTableCard(
        columns: const ['Order ID', 'Customer', 'Items', 'Total', 'Address', 'Status', 'Actions'],
        rows: orders.map((order) {
          return [
            order[0],
            order[1],
            order[2],
            order[3],
            order[4],
            BadgeText(text: order[5], color: order[5] == 'Delivered' ? AppColors.green : order[5] == 'Pending' ? AppColors.gold : AppColors.blue),
            FilledButton.tonal(onPressed: () {}, child: Text(order[5] == 'Pending' ? 'Assign' : 'View')),
          ];
        }).toList(),
      ),
    );
  }
}

class ReportsPage extends StatelessWidget {
  const ReportsPage({super.key});

  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        const ResponsiveGrid(
          minTileWidth: 240,
          children: [
            ReportCard(icon: Icons.table_chart_rounded, title: 'Monthly Collection', text: 'Farmer-wise milk collection summary for March 2025.'),
            ReportCard(icon: Icons.payments_rounded, title: 'Payment Report', text: 'Paid and pending payment ledger for March 2025.'),
            ReportCard(icon: Icons.shopping_bag_rounded, title: 'Sales Report', text: 'Order and revenue breakdown for March 2025.'),
            ReportCard(icon: Icons.local_shipping_rounded, title: 'Delivery Report', text: 'Route and delivery performance for March 2025.'),
          ],
        ),
        const SizedBox(height: 20),
        AppCard(
          title: 'Monthly Collection - March 2025',
          child: DataTableCard(
            columns: const ['Farmer', 'Village', 'Liters', 'Rate', 'Amount'],
            rows: const [
              ['Ramesh Patel', 'Anand', '1,240 L', '₹35', '₹43,400'],
              ['Suresh Yadav', 'Nadiad', '980 L', '₹35', '₹34,300'],
              ['Mahesh Kumar', 'Borsad', '1,125 L', '₹35', '₹39,375'],
              ['Total', '-', '3,345 L', '-', '₹1,17,075'],
            ],
          ),
        ),
      ],
    );
  }
}

class AppCard extends StatelessWidget {
  const AppCard({super.key, required this.title, required this.child, this.subtitle, this.trailing});

  final String title;
  final String? subtitle;
  final Widget? trailing;
  final Widget child;

  @override
  Widget build(BuildContext context) {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(22),
      decoration: BoxDecoration(
        color: AppColors.milkWhite,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: const Color(0x116B3D2E)),
        boxShadow: const [BoxShadow(color: Color(0x173D1A0F), blurRadius: 26, offset: Offset(0, 8))],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(title, style: const TextStyle(fontSize: 21, fontWeight: FontWeight.w900, color: AppColors.brownDark)),
                    if (subtitle != null) ...[
                      const SizedBox(height: 3),
                      Text(subtitle!, style: const TextStyle(color: AppColors.gray, fontSize: 13)),
                    ],
                  ],
                ),
              ),
              if (trailing != null) trailing!,
            ],
          ),
          const SizedBox(height: 20),
          child,
        ],
      ),
    );
  }
}

class StatCard extends StatelessWidget {
  const StatCard({super.key, required this.icon, required this.value, required this.label, required this.change, required this.color});

  final IconData icon;
  final String value;
  final String label;
  final String change;
  final Color color;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(22),
      decoration: BoxDecoration(
        color: AppColors.milkWhite,
        borderRadius: BorderRadius.circular(16),
        border: Border(top: BorderSide(color: color, width: 4)),
        boxShadow: const [BoxShadow(color: Color(0x173D1A0F), blurRadius: 26, offset: Offset(0, 8))],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          CircleAvatar(backgroundColor: color.withOpacity(.12), foregroundColor: color, child: Icon(icon)),
          const SizedBox(height: 14),
          Text(value, style: const TextStyle(fontSize: 28, fontWeight: FontWeight.w900, color: AppColors.brownDark)),
          const SizedBox(height: 4),
          Text(label, style: const TextStyle(color: AppColors.gray, fontSize: 13)),
          const SizedBox(height: 8),
          Text(change, style: TextStyle(color: color, fontSize: 12, fontWeight: FontWeight.w700)),
        ],
      ),
    );
  }
}

class ResponsiveGrid extends StatelessWidget {
  const ResponsiveGrid({super.key, required this.children, this.minTileWidth = 220});

  final List<Widget> children;
  final double minTileWidth;

  @override
  Widget build(BuildContext context) {
    return LayoutBuilder(builder: (context, constraints) {
      final count = (constraints.maxWidth / minTileWidth).floor().clamp(1, 4);
      return GridView.count(
        crossAxisCount: count,
        shrinkWrap: true,
        crossAxisSpacing: 18,
        mainAxisSpacing: 18,
        childAspectRatio: 1.55,
        physics: const NeverScrollableScrollPhysics(),
        children: children,
      );
    });
  }
}

class DataTableCard extends StatelessWidget {
  const DataTableCard({super.key, required this.columns, required this.rows});

  final List<String> columns;
  final List<List<Object>> rows;

  @override
  Widget build(BuildContext context) {
    return SingleChildScrollView(
      scrollDirection: Axis.horizontal,
      child: DataTable(
        headingRowColor: MaterialStateProperty.all(AppColors.grayLight),
        columns: columns.map((text) => DataColumn(label: Text(text.toUpperCase(), style: const TextStyle(fontSize: 11, color: AppColors.gray, fontWeight: FontWeight.w900)))).toList(),
        rows: rows.map((row) {
          return DataRow(
            cells: row.map((cell) {
              if (cell is Widget) return DataCell(cell);
              return DataCell(Text('$cell', style: const TextStyle(fontWeight: FontWeight.w600)));
            }).toList(),
          );
        }).toList(),
      ),
    );
  }
}

class BarChart extends StatelessWidget {
  const BarChart({super.key, required this.values, required this.color});

  final List<int> values;
  final Color color;

  @override
  Widget build(BuildContext context) {
    final max = values.reduce((a, b) => a > b ? a : b);
    return Row(
      crossAxisAlignment: CrossAxisAlignment.end,
      children: values.map((value) {
        return Expanded(
          child: Padding(
            padding: const EdgeInsets.symmetric(horizontal: 4),
            child: Column(
              mainAxisAlignment: MainAxisAlignment.end,
              children: [
                Text('$value', style: const TextStyle(fontSize: 11, fontWeight: FontWeight.w900)),
                const SizedBox(height: 4),
                AnimatedContainer(
                  duration: const Duration(milliseconds: 400),
                  height: 120 * value / max,
                  decoration: BoxDecoration(
                    color: color,
                    borderRadius: const BorderRadius.vertical(top: Radius.circular(8)),
                  ),
                ),
              ],
            ),
          ),
        );
      }).toList(),
    );
  }
}

class BadgeText extends StatelessWidget {
  const BadgeText({super.key, required this.text, required this.color});

  final String text;
  final Color color;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
      decoration: BoxDecoration(color: color.withOpacity(.12), borderRadius: BorderRadius.circular(20)),
      child: Text(text, style: TextStyle(color: color, fontSize: 12, fontWeight: FontWeight.w900)),
    );
  }
}

class StatusBadge extends StatelessWidget {
  const StatusBadge({super.key, required this.text, required this.color});

  final String text;
  final Color color;

  @override
  Widget build(BuildContext context) => BadgeText(text: text, color: color);
}

class FeaturePanel extends StatelessWidget {
  const FeaturePanel({super.key, required this.icon, required this.title, required this.text, required this.color});

  final IconData icon;
  final String title;
  final String text;
  final Color color;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(18),
      decoration: BoxDecoration(color: color.withOpacity(.07), borderRadius: BorderRadius.circular(12), border: Border.all(color: color.withOpacity(.16))),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(icon, color: color, size: 30),
          const SizedBox(height: 12),
          Text(title, style: TextStyle(color: color, fontWeight: FontWeight.w900)),
          const SizedBox(height: 8),
          Text(text, style: const TextStyle(color: Color(0xFF555555), height: 1.4)),
        ],
      ),
    );
  }
}

class ReportCard extends StatelessWidget {
  const ReportCard({super.key, required this.icon, required this.title, required this.text});

  final IconData icon;
  final String title;
  final String text;

  @override
  Widget build(BuildContext context) {
    return AppCard(
      title: title,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(icon, color: AppColors.gold, size: 42),
          const SizedBox(height: 12),
          Text(text, style: const TextStyle(color: AppColors.gray)),
          const SizedBox(height: 12),
          FilledButton.tonal(
            onPressed: () {},
            child: Row(
              mainAxisSize: MainAxisSize.min,
              children: const [
                Icon(Icons.download_rounded),
                SizedBox(width: 8),
                Text('Excel Sheet'),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

class TaskTile extends StatelessWidget {
  const TaskTile(this.title, this.badge, this.icon, this.color, this.onTap, {super.key});

  final String title;
  final String badge;
  final IconData icon;
  final Color color;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 10),
      child: InkWell(
        borderRadius: BorderRadius.circular(10),
        onTap: onTap,
        child: Container(
          padding: const EdgeInsets.all(12),
          decoration: BoxDecoration(color: color.withOpacity(.07), borderRadius: BorderRadius.circular(10)),
          child: Row(
            children: [
              Icon(icon, color: color),
              const SizedBox(width: 10),
              Expanded(child: Text(title, style: const TextStyle(fontWeight: FontWeight.w700))),
              BadgeText(text: badge, color: color),
            ],
          ),
        ),
      ),
    );
  }
}

class PriceFields extends StatelessWidget {
  const PriceFields({super.key, required this.cow, required this.buffalo, required this.mixed});

  final TextEditingController cow;
  final TextEditingController buffalo;
  final TextEditingController mixed;

  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        TextField(controller: cow, keyboardType: TextInputType.number, decoration: const InputDecoration(labelText: 'Cow Milk Price (₹/L)', prefixIcon: Icon(Icons.currency_rupee_rounded))),
        const SizedBox(height: 10),
        TextField(controller: buffalo, keyboardType: TextInputType.number, decoration: const InputDecoration(labelText: 'Buffalo Milk Price (₹/L)', prefixIcon: Icon(Icons.currency_rupee_rounded))),
        const SizedBox(height: 10),
        TextField(controller: mixed, keyboardType: TextInputType.number, decoration: const InputDecoration(labelText: 'Mixed Milk Price (₹/L)', prefixIcon: Icon(Icons.currency_rupee_rounded))),
      ],
    );
  }
}

class PricePreview extends StatelessWidget {
  const PricePreview({super.key, required this.customer, required this.farmer});

  final Map<String, int> customer;
  final Map<String, int> farmer;

  @override
  Widget build(BuildContext context) {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(color: AppColors.gold.withOpacity(.08), borderRadius: BorderRadius.circular(12)),
      child: Text(
        'Customer: Cow ₹${customer['Cow']} | Buffalo ₹${customer['Buffalo']} | Mixed ₹${customer['Mixed']}\n'
        'Farmer: Cow ₹${farmer['Cow']} | Buffalo ₹${farmer['Buffalo']} | Mixed ₹${farmer['Mixed']}',
        style: const TextStyle(color: AppColors.brownDark, fontWeight: FontWeight.w800, height: 1.5),
      ),
    );
  }
}

class SectionLabel extends StatelessWidget {
  const SectionLabel(this.text, {super.key});

  final String text;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 10),
      child: Text(text, style: const TextStyle(color: AppColors.green, fontWeight: FontWeight.w900)),
    );
  }
}

class ExpandedIf extends StatelessWidget {
  const ExpandedIf({super.key, required this.enabled, required this.child, this.flex = 1});

  final bool enabled;
  final int flex;
  final Widget child;

  @override
  Widget build(BuildContext context) {
    if (!enabled) return child;
    return Expanded(flex: flex, child: child);
  }
}

class NavItem {
  const NavItem(this.section, this.icon, this.label);

  final AdminSection section;
  final IconData icon;
  final String label;
}

class Farmer {
  Farmer(this.id, this.name, this.village, this.cows, this.avgLiters, this.status);

  final String id;
  final String name;
  final String village;
  final int cows;
  final int avgLiters;
  String status;
}

class DeliveryBoy {
  DeliveryBoy(this.id, this.name, this.phone, this.aadhaar);

  final String id;
  final String name;
  final String phone;
  final String aadhaar;
}

String titleCase(String value) => value.isEmpty ? value : value[0].toUpperCase() + value.substring(1);

Color statusColor(String status) {
  return switch (status) {
    'approved' => AppColors.green,
    'pending' => AppColors.gold,
    'rejected' => AppColors.red,
    _ => AppColors.blue,
  };
}
