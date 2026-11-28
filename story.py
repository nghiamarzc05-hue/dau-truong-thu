# -*- coding: utf-8 -*-
"""
Story scripts for Dau Truong Thu (serious fantasy adventure).
Each script is a list of (speaker, display_name, text) lines.
speaker: "hero" | "elder" | "beast:<Element>:<stage>" (portrait from turntable frames)
"""

STORY_SCRIPTS = {
    "intro0": [
        ("elder", "Trưởng Làng Tùng", "Cháu đến rồi à. Ngồi đi... chuyện trong thung lũng đang tệ hơn từng ngày."),
        ("hero", "Bạn", "Cháu nghe nói linh thú trong làng bắt đầu nổi loạn. Có thật không, Trưởng làng?"),
        ("elder", "Trưởng Làng Tùng", "Thật. Linh Khí nuôi dưỡng vùng đất này đang bị thứ gì đó rút cạn. Linh thú nhiễm Hắc Vụ sẽ mất hết lý trí."),
        ("elder", "Trưởng Làng Tùng", "Cháu là người chăn thú giỏi nhất làng. Ta giao thung lũng này cho cháu."),
        ("hero", "Bạn", "Cháu sẽ tìm ra kẻ đứng sau chuyện này. Bắt đầu từ Rừng Sồi, nơi Hắc Vụ xuất hiện đầu tiên!"),
    ],
    "intro1": [
        ("hero", "Bạn", "Hắc Vụ ở đây còn mỏng... nhưng cây cối đã bắt đầu héo úa."),
        ("beast:Mộc:1", "Nai Hoa Hoang", "Gừ...! Mùi của con người... tránh xa khu rừng của ta!"),
        ("hero", "Bạn", "Nó không còn nhận ra người nữa rồi. Phải đánh cho nó tỉnh lại thôi!"),
    ],
    "outro1": [
        ("hero", "Bạn", "Hắc Vụ tan rồi... Nai Hoa cũng bình tĩnh lại."),
        ("hero", "Bạn", "Nhưng đây mới chỉ là bìa rừng. Càng vào sâu, Hắc Vụ càng dày. Đi tiếp thôi."),
    ],
    "intro2": [
        ("hero", "Bạn", "Nước suối đục ngầu... đến nguồn nước cũng bị nhiễm rồi sao?"),
        ("beast:Thủy:1", "Cóc Thủy Tinh", "Ộp...! Kẻ nào dám bén mảng tới suối của ta...!"),
        ("hero", "Bạn", "Lại một linh thú mất trí. Xin lỗi nhé, ta phải thanh tẩy cho ngươi!"),
    ],
    "outro2": [
        ("hero", "Bạn", "Dòng suối trong lại rồi. Ít nhất làng sẽ có nước sạch."),
        ("hero", "Bạn", "Khoan... dưới đáy suối có thứ gì phát sáng? Một vết nứt... Hắc Vụ đang rò ra từ lòng đất!"),
    ],
    "intro3": [
        ("hero", "Bạn", "Gió trên đồi mang theo mùi khét... và tiếng gầm."),
        ("beast:Lôi:1", "Hổ Sấm Con", "GRÀO! Đồi này là của ta! Lui lại, con người!"),
        ("hero", "Bạn", "Tốc độ của nó nhanh như chớp. Phải cẩn thận mới được."),
    ],
    "outro3": [
        ("hero", "Bạn", "Thắng rồi... Hổ Sấm tỉnh lại, nó vừa nói gì đó về 'tiếng gọi từ vực sâu'."),
        ("hero", "Bạn", "'Tiếng gọi'...? Chẳng lẽ có thứ gì đang điều khiển chúng từ xa?"),
    ],
    "intro4": [
        ("hero", "Bạn", "Nóng quá... khe nứt này sâu không thấy đáy."),
        ("beast:Hỏa:1", "Hỏa Kỳ Lân Con", "Lửa... lửa cháy mãi không tắt... thiêu rụi tất cả!"),
        ("hero", "Bạn", "Hắc Vụ ở đây đặc quánh. Nó đang đau đớn... ta sẽ giải thoát cho ngươi!"),
    ],
    "outro4": [
        ("hero", "Bạn", "Trong khe nứt có dấu vết đào bới... không phải tự nhiên mà có."),
        ("hero", "Bạn", "Ai đó đã cố tình khoan sâu vào lòng đất để thả Hắc Vụ ra. Mọi chuyện đều có bàn tay sắp đặt."),
    ],
    "intro5": [
        ("hero", "Bạn", "Đầm lầy này im lặng đến rợn người."),
        ("beast:Thủy:2", "Băng Giáp Thần Quy", "Kẻ xâm nhập... sẽ chìm xuống đáy bùn cùng ta..."),
        ("hero", "Bạn", "Vỏ băng dày quá. Nhưng ta không lùi đâu!"),
    ],
    "outro5": [
        ("hero", "Bạn", "Thần Quy tỉnh lại rồi. Nó đã sống ở đây hàng trăm năm..."),
        ("hero", "Bạn", "Nó nói: 'Kẻ mặc áo choàng đen đứng trên Đỉnh Sấm Sét mỗi đêm trăng.' — manh mối đầu tiên về kẻ chủ mưu!"),
    ],
    "intro6": [
        ("hero", "Bạn", "Đây là nơi kẻ áo choàng đen xuất hiện. Sấm sét quanh năm không dứt."),
        ("beast:Lôi:2", "Lôi Báo Siêu Tốc", "Ngươi đến muộn rồi, con người! Chủ nhân đã lấy đủ Linh Khí!"),
        ("hero", "Bạn", "'Chủ nhân'...? Ngươi chỉ là tay sai bị lợi dụng thôi. Tỉnh lại đi!"),
    ],
    "outro6": [
        ("hero", "Bạn", "Lôi Báo gục xuống, miệng vẫn lẩm bẩm: 'Vực Sâu... ngài ấy sắp tỉnh giấc...'"),
        ("hero", "Bạn", "Và đây là... Trứng Lôi Thần! Linh Khí ngưng tụ thành trứng. Phải mang theo, nó sẽ nở thành một đồng minh mạnh."),
    ],
    "intro7": [
        ("hero", "Bạn", "Núi lửa sắp phun trào... không, là có thứ gì đang khuấy động nó."),
        ("beast:Hỏa:2", "Hỏa Nham Chiến Long", "TA NGỦ NGÀN NĂM... KẺ NÀO ĐÁNH THỨC TA...!"),
        ("hero", "Bạn", "Chiến Long cổ xưa cũng bị Hắc Vụ chạm tới rồi sao?! Trận này không dễ đâu."),
    ],
    "outro7": [
        ("hero", "Bạn", "Chiến Long tỉnh táo lại... nó nhìn về phía Vực Sâu Bóng Tối."),
        ("hero", "Bạn", "'Cảm ơn, nhóc con. Kẻ ngươi tìm không ở đây. Hắn ở dưới Vực Sâu, canh giữ thứ đang tỉnh giấc.'"),
        ("hero", "Bạn", "Vậy thì điểm đến cuối cùng đã rõ. Vực Sâu Bóng Tối!"),
    ],
    "intro8": [
        ("hero", "Bạn", "Đây rồi... nơi Linh Khí của cả thung lũng bị hút về."),
        ("beast:Bóng Tối:3", "Hắc Long Ma Hoàng", "CUỐI CÙNG CŨNG ĐẾN, KẺ CHĂN THÚ NHỎ BÉ."),
        ("hero", "Bạn", "Ngươi là kẻ đứng sau tất cả?!"),
        ("beast:Bóng Tối:3", "Hắc Long Ma Hoàng", "TA CHỈ LÀ NẠN NHÂN ĐẦU TIÊN. HẮC VỤ NGẤM VÀO TA TRƯỚC TIÊN... VÀ TA KHÔNG CÒN KIỂM SOÁT ĐƯỢC NỮA. ĐÁNH BẠI TA... TRƯỚC KHI QUÁ MUỘN!"),
    ],
    "outro8": [
        ("beast:Bóng Tối:3", "Hắc Long Ma Hoàng", "Khà... cảm ơn... nhóc con. Lần đầu tiên sau bao năm, đầu ta tỉnh táo."),
        ("hero", "Bạn", "Vậy kẻ thật sự đứng sau là ai? Ai đã thả Hắc Vụ vào thung lũng?"),
        ("beast:Bóng Tối:3", "Hắc Long Ma Hoàng", "Ta không biết mặt hắn. Ta chỉ biết... Hắc Vụ vẫn còn rò ra từ sâu hơn nữa. Thứ ở dưới đó... còn cổ xưa hơn cả ta."),
        ("hero", "Bạn", "Thung lũng tạm yên. Nhưng hành trình của mình... có lẽ mới chỉ bắt đầu."),
        ("hero", "Bạn", "Về làng thôi. Mọi người đang chờ. Còn chuyện dưới Vực Sâu... để ngày mai tính tiếp."),
    ],
}
