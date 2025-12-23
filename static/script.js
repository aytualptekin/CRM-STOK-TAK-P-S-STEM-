/**
 * Sepete ürün ekler
 * @param {string} productName - Ürün adı
 * @param {number} index - Ürün index'i (quantity input ID için)
 * @param {number} currentStock - Mevcut stok miktarı
 */
function addToCart(productName, index, currentStock) {
    // Miktar input'unu al
    const quantityInput = document.getElementById(`quantity-${index}`);
    const quantity = parseInt(quantityInput.value);
    
    // Validasyon
    if (isNaN(quantity) || quantity <= 0) {
        showMessage('Lütfen geçerli bir miktar giriniz', 'error');
        return;
    }
    
    if (quantity > currentStock) {
        showMessage(`Yeterli stok yok. Mevcut stok: ${currentStock} adet`, 'error');
        return;
    }
    
    // Sepete ekle butonunu devre dışı bırak
    const addBtn = quantityInput.nextElementSibling;
    addBtn.disabled = true;
    addBtn.textContent = 'Ekleniyor...';
    
    // API'ye istek gönder
    fetch('/api/cart/add', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({
            product_name: productName,
            quantity: quantity
        })
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            showMessage(data.message, 'success');
            updateCartCount(data.cart_count);
            quantityInput.value = 1; // Miktarı sıfırla
        } else {
            showMessage(data.message, 'error');
        }
        addBtn.disabled = false;
        addBtn.textContent = 'Sepete Ekle';
    })
    .catch(error => {
        showMessage('Bir hata oluştu: ' + error.message, 'error');
        addBtn.disabled = false;
        addBtn.textContent = 'Sepete Ekle';
    });
}

/**
 * Sepetteki ürün miktarını günceller
 * @param {string} productName - Ürün adı
 * @param {number} quantity - Yeni miktar
 * @param {number} index - Ürün index'i (fiyat güncelleme için)
 */
function updateCartQuantity(productName, quantity, index) {
    const quantityNum = parseInt(quantity);
    
    // Validasyon
    if (isNaN(quantityNum) || quantityNum <= 0) {
        showMessage('Lütfen geçerli bir miktar giriniz', 'error');
        // Eski değere geri dön
        location.reload();
        return;
    }
    
    // API'ye istek gönder
    fetch('/api/cart/update', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({
            product_name: productName,
            quantity: quantityNum
        })
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            showMessage(data.message, 'success');
            updateCartCount(data.cart_count);
            
            // Toplam fiyatı güncelle
            updateTotalPrice(data.total);
            
            // Ürün fiyatını güncelle
            if (index) {
                const cartItem = document.querySelector(`[data-product="${productName}"]`);
                if (cartItem) {
                    const priceElement = document.getElementById(`price-${index}`);
                    if (priceElement) {
                        // Fiyat bilgisini almak için sayfayı yenile (veya API'den al)
                        // Şimdilik sayfayı yenile
                        setTimeout(() => {
                            location.reload();
                        }, 500);
                    }
                }
            }
        } else {
            showMessage(data.message, 'error');
            // Hata durumunda sayfayı yenile
            setTimeout(() => {
                location.reload();
            }, 1000);
        }
    })
    .catch(error => {
        showMessage('Bir hata oluştu: ' + error.message, 'error');
        setTimeout(() => {
            location.reload();
        }, 1000);
    });
}

/**
 * Toplam fiyatı günceller
 * @param {number} total - Yeni toplam fiyat
 */
function updateTotalPrice(total) {
    const totalElement = document.getElementById('total-amount');
    if (totalElement) {
        totalElement.textContent = total.toFixed(2);
    }
}

/**
 * Sepetten ürün çıkarır
 * @param {string} productName - Ürün adı
 */
function removeFromCart(productName) {
    fetch('/api/cart/remove', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({
            product_name: productName
        })
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            showMessage(data.message, 'success');
            updateCartCount(data.cart_count);
            // Sepet sayfasındaysa sayfayı yenile
            if (window.location.pathname === '/cart') {
                setTimeout(() => {
                    window.location.reload();
                }, 500);
            }
        } else {
            showMessage(data.message, 'error');
        }
    })
    .catch(error => {
        showMessage('Bir hata oluştu: ' + error.message, 'error');
    });
}

/**
 * Sepeti temizler
 */
function clearCart() {
    if (!confirm('Sepeti temizlemek istediğinize emin misiniz?')) {
        return;
    }
    
    fetch('/api/cart/clear', {
        method: 'POST'
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            showMessage(data.message, 'success');
            updateCartCount(0);
            if (window.location.pathname === '/cart') {
                setTimeout(() => {
                    window.location.reload();
                }, 500);
            }
        }
    })
    .catch(error => {
        showMessage('Bir hata oluştu: ' + error.message, 'error');
    });
}

/**
 * Sepetteki ürünleri satın alır
 */
function checkout(discountId = null) {
    if (!confirm('Sepetteki tüm ürünleri satın almak istediğinize emin misiniz?')) {
        return;
    }
    
    const checkoutBtn = document.querySelector('.checkout-btn');
    checkoutBtn.disabled = true;
    checkoutBtn.textContent = 'İşleniyor...';
    
    const body = {};
    if (discountId) {
        body.discount_id = parseInt(discountId);
    }
    
    fetch('/api/cart/checkout', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify(body)
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            showMessage(data.message + ` Toplam: ${data.total.toFixed(2)} TL`, 'success');
            updateCartCount(0);
            setTimeout(() => {
                window.location.href = '/';
            }, 2000);
        } else {
            let errorMsg = data.message;
            if (data.errors && data.errors.length > 0) {
                errorMsg += '\n' + data.errors.join('\n');
            }
            showMessage(errorMsg, 'error');
            if (data.purchased && data.purchased.length > 0) {
                // Bazı ürünler satın alındıysa sayfayı yenile
                setTimeout(() => {
                    window.location.reload();
                }, 2000);
            }
        }
        checkoutBtn.disabled = false;
        checkoutBtn.textContent = 'Satın Al';
    })
    .catch(error => {
        showMessage('Bir hata oluştu: ' + error.message, 'error');
        checkoutBtn.disabled = false;
        checkoutBtn.textContent = 'Satın Al';
    });
}

/**
 * Sepet sayısını günceller
 * @param {number} count - Sepet içindeki ürün sayısı
 */
function updateCartCount(count) {
    const cartCountElements = document.querySelectorAll('#cart-count');
    cartCountElements.forEach(el => {
        el.textContent = count;
    });
}

/**
 * Eski fonksiyon - geriye dönük uyumluluk için
 */
function purchaseProduct(productName, index, currentStock) {
    addToCart(productName, index, currentStock);
}

/**
 * Kullanıcıya mesaj gösterir
 * @param {string} text - Mesaj metni
 * @param {string} type - Mesaj tipi ('success' veya 'error')
 */
function showMessage(text, type) {
    const messageDiv = document.getElementById('message');
    messageDiv.textContent = text;
    messageDiv.className = `message ${type}`;
    messageDiv.classList.remove('hidden');
    
    // 3 saniye sonra mesajı gizle
    setTimeout(() => {
        messageDiv.classList.add('hidden');
    }, 3000);
}

// Sayfa yüklendiğinde miktar input'larına event listener ekle
document.addEventListener('DOMContentLoaded', function() {
    const quantityInputs = document.querySelectorAll('.quantity-input');
    
    quantityInputs.forEach(input => {
        input.addEventListener('change', function() {
            const max = parseInt(this.getAttribute('max'));
            const value = parseInt(this.value);
            
            if (value > max) {
                this.value = max;
                showMessage(`Maksimum ${max} adet satın alabilirsiniz`, 'error');
            }
            
            if (value < 1) {
                this.value = 1;
            }
        });
    });
});

