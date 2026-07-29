-- Sample data for demonstration and defence screenshots.
-- Stock is consistent: current_quantity = SUM(inbound) - SUM(outbound).

INSERT INTO supplier (id, name, contact_person, phone, address) VALUES
 (1, 'Langfang Huari Hardware Supply',   'Zhang Jianguo', '0316-5512340', '12 Xinhua Rd, Guangyang Dist, Langfang, Hebei'),
 (2, 'Sanhe Jingdong Appliance Wholesale','Li Haiyan',    '0316-3390871', '88 Xinggong E St, Yanjiao, Sanhe, Hebei'),
 (3, 'Beijing Shunfa PPE Co., Ltd.',     'Wang Zhenhua', '010-67894521', '6 Xingmao 2nd St, Tongzhou Dist, Beijing');

INSERT INTO customer (id, name, contact_person, phone, address) VALUES
 (1, 'Sanhe Convenience Supermarket',    'Zhao Lijuan',  '0316-3112200', '45 Juyang W St, Sanhe, Hebei'),
 (2, 'Yanjiao Hongyuan Construction Site','Sun Liguo',   '0316-3329118', '203 Yingbin Rd, Yanjiao Dev Zone, Sanhe'),
 (3, 'Dachang Hardware Retail Store',    'Ma Wentao',    '0316-8821674', '17 Da''an St, Dachang, Hebei');

INSERT INTO product (id, name, specification, unit, purchase_price, selling_price, supplier_id) VALUES
 (1, 'Wire Plier 6 inch',        '6"/160mm',              'piece', 18.50,  26.00, 1),
 (2, 'Insulating Tape',          '18mm x 10m',            'roll',   3.20,   5.50, 3),
 (3, 'LED Energy-saving Bulb',   '15W E27',               'piece',  9.80,  15.00, 2),
 (4, 'Electric Kettle 1.7L',     '220V 1800W',            'set',   89.00, 129.00, 2),
 (5, 'Work Gloves Canvas',       'thickened cotton',      'pair',   4.50,   7.00, 3),
 (6, 'Concrete Nails',           '3cm / 500g per box',    'box',    6.80,  10.00, 1),
 (7, 'Socket Panel 5-hole',      '10A 250V',              'piece', 12.40,  19.90, 1),
 (8, 'Garbage Bags',             '45x50cm / 100 per pack','pack',   8.00,  12.00, 3),
 (9, 'Pedestal Fan 16 inch',     '220V 60W',              'set',  156.00, 219.00, 2),
 (10,'Cotton Mop',               'handle 1.2m',           'piece', 15.00,  22.00, 3);

INSERT INTO inventory (product_id, current_quantity, safety_threshold) VALUES
 (1, 120, 30), (2,   8, 50), (3, 340, 60), (4, 25, 20), (5,  15, 80),
 (6, 210, 40), (7,  96, 30), (8, 40, 60), (9, 18, 15), (10, 64, 25);

INSERT INTO inbound_record (product_id, supplier_id, quantity, unit_price, inbound_date, operator) VALUES
 (1, 1, 150, 18.50, '2026-07-20', 'Zhang Jianguo'),
 (3, 2, 400,  9.80, '2026-07-21', 'Li Haiyan'),
 (5, 3, 100,  4.50, '2026-07-22', 'Wang Zhenhua'),
 (4, 2,  40, 89.00, '2026-07-23', 'Li Haiyan'),
 (2, 3,  60,  3.20, '2026-07-24', 'Wang Zhenhua'),
 (6, 1, 250,  6.80, '2026-07-27', 'Zhang Jianguo'),
 (7, 1, 120, 12.40, '2026-07-28', 'Zhang Jianguo'),
 (8, 3,  60,  8.00, '2026-07-29', 'Wang Zhenhua'),
 (9, 2,  30,156.00, '2026-07-30', 'Li Haiyan'),
 (10,3,  80, 15.00, '2026-07-31', 'Wang Zhenhua'),
 (4, 2,  20, 89.00, '2026-08-03', 'Li Haiyan'),
 (3, 2, 100,  9.80, '2026-08-04', 'Li Haiyan');

INSERT INTO outbound_record (product_id, customer_id, quantity, unit_price, outbound_date, operator) VALUES
 (1, 1,  30, 26.00, '2026-08-05', 'Zhao Lijuan'),
 (2, 2,  52,  5.50, '2026-08-05', 'Sun Liguo'),
 (3, 1, 120, 15.00, '2026-08-06', 'Zhao Lijuan'),
 (3, 3,  40, 15.00, '2026-08-07', 'Ma Wentao'),
 (4, 1,  35,129.00, '2026-08-07', 'Zhao Lijuan'),
 (5, 2,  85,  7.00, '2026-08-10', 'Sun Liguo'),
 (6, 2,  40, 10.00, '2026-08-11', 'Sun Liguo'),
 (7, 3,  24, 19.90, '2026-08-12', 'Ma Wentao'),
 (8, 1,  20, 12.00, '2026-08-13', 'Zhao Lijuan'),
 (9, 1,  12,219.00, '2026-08-14', 'Zhao Lijuan'),
 (10,3,  16, 22.00, '2026-08-17', 'Ma Wentao');
