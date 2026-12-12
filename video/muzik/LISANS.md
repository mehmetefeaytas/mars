# Fon Müziği — Lisans Kaydı

**Dosya:** `video/muzik/arkafon.mp3`
**Parça:** "Ambient Light Background Corporate"
**Sanatçı:** 331music
**Kaynak:** Pixabay Music — https://pixabay.com/music/corporate-ambient-light-background-corporate-603107
**Lisans:** Pixabay Content License (ticari kullanım dâhil ücretsiz, atıf zorunlu değil)

## Lisans özeti
Pixabay Content License, bu parçanın ticari ve ticari olmayan projelerde,
değiştirilerek veya değiştirilmeden kullanılmasına izin verir. Atıf gerekmez;
yine de kaynağı burada belgeliyoruz.

**Yasaklar:** Parçayı olduğu gibi yeniden satmak veya "stok müzik" olarak
dağıtmak. Video bu kapsamda değil.

## Videoda nasıl kullanılıyor
- 140 sn'lik parça, 6 sn çapraz geçişle döngülenip video süresine (191 sn) uzatıldı.
- Seviye **ölçülerek** ayarlandı: konuşmanın 18 dB altı.
- `sidechaincompress` ile ducking: konuşma varken müzik ~7 dB daha kısılıyor,
  susunca açılıyor. Sabit seviyede karıştırmak ya konuşmayı boğar ya da
  müziği duyulmaz kılar.
- 55 Hz altı ve 7 kHz üstü kesildi (konuşma netliği için).

## Yeniden üretim
```bash
# Müzik dosyasını yerleştir (bu dizine, arkafon.mp3 adıyla)
cp arkafon.mp3 /private/var/folders/.../T/mars-demo/muzik.wav  # 48k mono wav
# veya doğrudan:
ffmpeg -i arkafon.mp3 -ac 1 -ar 48000 /private/var/folders/.../T/mars-demo/muzik.wav
.venv/bin/python scripts/record_demo.py
```
Müzik olmadan üretmek için: `MARS_NO_MUSIC=1 .venv/bin/python scripts/record_demo.py`
