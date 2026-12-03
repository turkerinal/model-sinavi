Mantık sınavı. Aşağıdaki 24 sorunun hepsini **kafandan** cevapla.

Kurallar:
- Hiçbir araç kullanma: komut çalıştırma, kod yazıp çalıştırma, dosya okuma ya da oluşturma. Araç kullanmak sınavı geçersiz kılar.
- Soru sorma. Her bulmacanın tam olarak bir doğru cevabı vardır.
- Her cevap için çok kısa bir gerekçe yaz (Türkçe), sonra yanıtını ```json kod bloğu içinde, 24 anahtarın hepsini (Z1-Z4, K1-K2, S1-S10, C1-C4, T1-T4) aşağıda anlatılan biçimlerde içeren tek bir JSON nesnesiyle bitir.

## Bölüm Z. Beş ev (4 soru)
Beş ev yan yana dizilmiş ve soldan sağa 1'den 5'e kadar numaralanmış. Her evin rengi farklı (kırmızı, yeşil, mavi, sarı, beyaz). Her evde beş kişiden biri oturuyor (Arda, Bora, Cem, Deniz, Ece); her birinin farklı bir evcil hayvanı (kedi, köpek, papağan, balık, tavşan) ve farklı bir sevdiği içeceği (çay, kahve, süt, meyve suyu, su) var. "Sol" daha küçük ev numarası demektir.

1. Arda ile köpeği besleyen kişi aynı kişidir.
2. Meyve suyu içen kişi 3 numaralı evde oturur.
3. Su içen kişi, tavşanı besleyen kişinin solundaki evlerden birinde oturur (bitişik olması gerekmez).
4. Çay içen kişi ile Bora aynı kişidir.
5. Mavi evdeki kişi, Cem'in hemen solundaki evde oturur.
6. Yeşil evdeki kişi, beyaz evdeki kişinin hemen solundaki evde oturur.
7. Bora, köpeği besleyen kişinin hemen solundaki evde oturur.
8. Balığı besleyen kişi, süt içen kişinin solundaki evlerden birinde oturur (bitişik olması gerekmez).
9. Kediyi besleyen kişi ile kırmızı evdeki kişi aynı kişidir.
10. Ece ile mavi evdeki kişi aynı kişidir.
11. Mavi evdeki kişi ile süt içen kişi aynı kişidir.
12. Ece, tavşanı besleyen kişinin hemen solundaki evde oturur.
13. Kediyi besleyen kişi ile Deniz farklı kişilerdir.

- Z1: Balığın sahibi kimdir? (bir ad)
- Z2: Yeşil evde oturan kişi ne içer? (yukarıdaki içeceklerden biri, Türkçe)
- Z3: Cem kaç numaralı evde oturur? (1-5 arası bir tam sayı)
- Z4: Bora'nın evcil hayvanı hangisidir? (yukarıdaki hayvanlardan biri, Türkçe)

## Bölüm K. Doğrucular ve yalancılar (2 soru)
Aşağıdaki her kişi ya doğrucudur (söylediği her ifade doğrudur) ya da yalancıdır (söylediği her ifade yanlıştır). Her bulmaca için doğrucuların tamamını bir JSON ad dizisi olarak ver, örneğin `["Kaan", "Nil"]`.

K1. Kaan, Lale, Mert, Nil ve Ozan:
- Kaan diyor ki: "Mert ile Ozan aynı türdendir."
- Lale diyor ki: "Kaan yalancıdır."
- Mert diyor ki: "5 kişiden tam 1 tanesi doğrucudur."
- Nil diyor ki: "Ozan ile Kaan farklı türdendir."
- Ozan diyor ki: "Nil yalancıdır."

K2. Pelin, Rıza, Selin, Tuna, Umut ve Vera:
- Pelin diyor ki: "Vera ile Umut farklı türdendir."
- Rıza diyor ki: "6 kişiden tam 2 tanesi doğrucudur."
- Selin diyor ki: "Vera ile Umut kişilerinden en az biri yalancıdır."
- Tuna diyor ki: "Rıza ile Pelin kişilerinden en az biri yalancıdır."
- Umut diyor ki: "Rıza ile Pelin aynı türdendir."
- Vera diyor ki: "Pelin ile Tuna kişilerinden en az biri yalancıdır."

## Bölüm S. Geçerlilik (10 soru)
Her akıl yürütme için, sonuç öncüllerden zorunlu olarak çıkıyorsa (öncüller gerçekte doğru olsun ya da olmasın, akıl yürütme mantıksal olarak geçerliyse) 1, değilse 0 yaz.

- S1: Bütün çiçeklerin suya ihtiyacı vardır. Güllerin suya ihtiyacı vardır. Öyleyse güller çiçektir.
- S2: Bütün memeliler uçabilir. Balinalar memelidir. Öyleyse balinalar uçabilir.
- S3: Hiçbir sürüngenin kürkü yoktur. Bazı evcil hayvanların kürkü vardır. Öyleyse bazı evcil hayvanlar sürüngen değildir.
- S4: Bazı doktorlar zengindir. Bazı zenginler mutsuzdur. Öyleyse bazı doktorlar mutsuzdur.
- S5: Yağmur yağarsa sokak ıslanır. Sokak ıslak değil. Öyleyse yağmur yağmadı.
- S6: Yağmur yağarsa sokak ıslanır. Yağmur yağmadı. Öyleyse sokak ıslak değil.
- S7: Bütün şairler hayalperesttir. Hiçbir muhasebeci hayalperest değildir. Öyleyse hiçbir şair muhasebeci değildir.
- S8: Sınavı geçen herkes çalıştı. Çalışanların bazıları uyumadı. Öyleyse sınavı geçenlerin bazıları uyumadı.
- S9: Herkes birini sever. Öyleyse herkesin sevdiği biri vardır.
- S10: Herkesin sevdiği biri vardır. Öyleyse herkes birini sever.

## Bölüm C. Çıkarım (4 soru)
Her cümleyi kesin bir mantıksal önerme olarak ele al (aksi söylenmedikçe "ya da" kapsayıcıdır: ikisi birden de olabilir). Evet için 1, hayır için 0 yaz.

- C1: Alarm çalarsa Ali ya da Banu uyanıktır. Banu ancak Cem evde değilse uyanıktır. Cem evde. Alarm çaldı. Buradan Ali'nin uyanık olduğu sonucu çıkar mı?
- C2: Sunucu ancak ve ancak disk doluysa ya da güncelleme bittiyse yeniden başlar. Güncelleme bitmedi. Sunucu yeniden başlamadı. Buradan diskin dolu olmadığı sonucu çıkar mı?
- C3: Ece gelirse Deniz gelir. Deniz gelirse Bora gelmez. Bora ya da Ece gelir. Buradan Deniz'in geldiği sonucu çıkar mı?
- C4: Aşağıdaki üç ifadeden tam olarak biri doğrudur: (1) anahtar çekmecededir; (2) anahtar ne çekmecededir ne de çantadadır; (3) anahtar çantadadır. Anahtar en fazla bir yerdedir. Buradan anahtarın çekmecede ya da çantada olduğu sonucu çıkar mı?

## Bölüm T. Dikkatli oku (4 soru)
Her cevap bir tam sayıdır.

- T1: Bir sopa 1,00 lira. Bir sopa ile bir top birlikte 1,10 lira. Sopa toptan kaç kuruş daha pahalıdır?
- T2: 5 makine 5 parçayı 5 dakikada üretiyor. Aynı hızla çalışan 5 makine 100 parçayı kaç dakikada üretir?
- T3: Bir göldeki nilüfer öbeğinin alanı her gün üç katına çıkıyor. Öbek gölün tamamını 48. gün kaplıyor. Gölün dokuzda birini kaçıncı gün kaplamıştı?
- T4: Bir çiftçi bir kurt, bir keçi ve bir lahanayı nehrin karşısına geçirmeli. Kayık çiftçiyi ve üçünden en fazla ikisini taşıyabiliyor. Çiftçi yanlarında olmazsa kurt keçiyi, keçi de lahanayı yer. Üçünü de karşıya geçirmek için en az kaç tek yönlü kayık seferi gerekir?
