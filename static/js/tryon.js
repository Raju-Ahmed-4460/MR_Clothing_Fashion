
/* AUVRIVA local photo-based styling preview. No external service, network upload, or AI inference. */

const tryOnState = {
    photo: null,
    photoUrl: null,
    loadingPhoto: false,
    photoEpoch: 0,
    itemId: null,
    size: null,
    x: 50,
    y: 44,
    width: 60,
    rotation: 0,
    opacity: 100,
    before: false,
    sprite: null,
    spritePromise: null,
    crops: {},
    drag: null
};

const tryOnTiles = {
    1: 0,
    2: 1,
    3: 2,
    4: 3,
    5: 4,
    6: 5
};

const tryOnCamera = '<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 7h4l2-3h6l2 3h4v14H3z"/><circle cx="12" cy="13.5" r="4"/></svg>';

function tryOnSupported(id) {
    return Object.prototype.hasOwnProperty.call(tryOnTiles, id);
}

function tryOnItems() {
    const seen = new Set();

    return cart.filter(c =>
        tryOnSupported(c.id) &&
        products.some(p => p.id === c.id) &&
        !seen.has(c.id + '|' + c.size) &&
        seen.add(c.id + '|' + c.size)
    );
}

function tryOnSelection() {
    const items = tryOnItems();

    let entry = items.find(c =>
        c.id === tryOnState.itemId &&
        c.size === tryOnState.size
    );

    if (!entry && items.length) {
        entry = items[0];
        setTryOnItem(entry.id, entry.size);
    }

    if (!entry) {
        tryOnState.itemId = null;
        tryOnState.size = null;
    }

    return entry
        ? {
            entry,
            product: products.find(p => p.id === entry.id)
        }
        : null;
}

function setTryOnItem(id, size) {
    tryOnState.itemId = Number(id);
    tryOnState.size = size;
    resetTryOnPose(false);
}

function resetTryOnPose(redraw = true) {
    const defaults = {
        1: [50, 42, 66],
        2: [50, 52, 53],
        3: [50, 40, 66],
        4: [50, 72, 35],
        5: [50, 39, 64],
        6: [50, 48, 65]
    };

    [
        tryOnState.x,
        tryOnState.y,
        tryOnState.width
    ] = defaults[tryOnState.itemId] || [50, 44, 60];

    tryOnState.rotation = 0;
    tryOnState.opacity = 100;
    tryOnState.before = false;

    if (redraw) {
        syncTryOnInputs();
        paintTryOn();
    }
}

function clearTryOnPhoto(redraw = true) {
    tryOnState.photoEpoch++;

    if (tryOnState.photoUrl) {
        URL.revokeObjectURL(tryOnState.photoUrl);
    }

    tryOnState.photo = null;
    tryOnState.photoUrl = null;
    tryOnState.drag = null;
    tryOnState.before = false;
    tryOnState.loadingPhoto = false;

    if (redraw) {
        const input = document.getElementById('tryon-file');

        if (input) {
            input.value = '';
        }

        refreshTryOnStage();
    }
}

function launchTryOn(id, size) {
    if (
        !cart.some(c => c.id === Number(id) && c.size === size) ||
        !tryOnSupported(id)
    ) {
        toast('Add a supported demo style to your bag first.');
        return;
    }

    if (role === 'public') {
        modal(
            'Try it on with My AUVRIVA',
            '<p>Open the demo customer account to preview this style on your own photo. The photo stays in this browser.</p><button class="primary" onclick="enterTryOnAccount(' +
            id +
            ',\'' +
            size +
            '\')">Continue to demo account</button>'
        );

        return;
    }

    if (role !== 'customer') {
        toast('Open the customer role to use the personal try-on studio.');
        return;
    }

    closeModal();
    setTryOnItem(id, size);
    go('Virtual try-on');
}

function enterTryOnAccount(id, size) {
    closeModal();
    changeRole('customer');
    launchTryOn(id, size);
}

function tryOnChoose(id, size) {
    if (
        role !== 'customer' ||
        !tryOnSupported(id) ||
        !cart.some(c => c.id === Number(id) && c.size === size)
    ) {
        return;
    }

    setTryOnItem(id, size);
    render();
}

function tryOnBagCard() {
    const available = tryOnItems().length;

    return '<section class="tryon-promo"><div class="tryon-promo-content"><div class="eyebrow">PERSONAL STYLE STUDIO</div><h2>See the look on you.</h2><p>Upload a photo and preview a selected bag item before checkout.</p><button class="primary" onclick="go(\'Virtual try-on\')">' +
        tryOnCamera +
        ' Open virtual try-on</button><span class="tryon-promo-note">' +
        (available
            ? available + ' supported style' + (available === 1 ? '' : 's') + ' in your bag'
            : 'Add a style to your bag to get started') +
        '</span></div><div class="tryon-promo-visual" aria-hidden="true"><div class="tryon-promo-frame">' +
        photo(1) +
        '<span>Try on</span></div><div class="tryon-promo-frame alt">' +
        photo(2) +
        '</div></div></section>';
}

function tryOnSlider(name, label, value, min, max, step, unit) {
    return '<div class="tryon-adjust"><label for="tryon-' +
        name +
        '">' +
        label +
        ' <output id="tryon-' +
        name +
        '-val">' +
        value +
        unit +
        '</output></label><input id="tryon-' +
        name +
        '" type="range" min="' +
        min +
        '" max="' +
        max +
        '" step="' +
        step +
        '" value="' +
        value +
        '" oninput="tryOnAdjust(\'' +
        name +
        '\',this.value)" aria-label="' +
        label +
        '"></div>';
}

function tryOnStudio() {
    if (role !== 'customer') {
        return '';
    }

    const selected = tryOnSelection();
    const items = tryOnItems();

    if (!selected) {
        return head(
            'Virtual try-on',
            'Preview a bag item on your own photo.'
        ) +
            '<div class="tryon-empty panel">' +
            tryOnCamera +
            '<h2>Your personal fitting studio</h2><p>Add a supported sample garment to your shopping bag first.</p><button class="primary" onclick="shopForCustomer()">Explore collection</button><button class="text-button" onclick="go(\'Shopping bag\')">View shopping bag</button><div class="tryon-privacy">' +
            icon('shield') +
            ' Your photo stays in this browser. No AI service or upload server is connected.</div></div>';
    }

    const { entry, product } = selected;

    return head(
        'Virtual try-on',
        'See how a style could look on you before you order.',
        '<button class="secondary" onclick="go(\'Shopping bag\')">' +
        icon('shop') +
        ' Back to bag</button>'
    ) +

        '<div class="tryon-layout"><section class="panel tryon-stage-panel"><div class="tryon-stage-head"><div><span class="eyebrow">YOUR PHOTO</span><h3>Style preview</h3></div><span class="tryon-mode">2D visual overlay</span></div>' +

        '<div class="tryon-stage" id="tryon-stage"><div class="tryon-placeholder" id="tryon-placeholder"><div class="tryon-photo-icon">' +
        tryOnCamera +
        '</div><h2>Start with your photo</h2><p>Choose a front-facing photo with your shoulders and body visible. For trousers, use a full-body photo.</p><label class="tryon-upload primary" for="tryon-file">' +
        tryOnCamera +
        ' Choose photo</label><small>JPG, PNG or WebP · up to 15 MB</small></div><canvas id="tryon-canvas" hidden aria-label="Preview of selected garment over your photo"></canvas><span class="tryon-stage-badge" id="tryon-stage-badge" hidden>Approximate preview</span></div>' +

        '<input type="file" id="tryon-file" accept="image/jpeg,image/png,image/webp" class="tryon-file" onchange="loadTryOnPhoto(this)" aria-label="Upload a photo for virtual try-on">' +

        '<div class="tryon-stage-actions"><div class="tryon-toggle" id="tryon-compare"><button class="tryon-toggle-on" id="tryon-after" onclick="tryOnCompare(false)">With outfit</button><button id="tryon-before" onclick="tryOnCompare(true)">Original</button></div><label class="secondary tryon-upload" for="tryon-file" id="tryon-change">Change photo</label><button class="text-button" id="tryon-remove" onclick="clearTryOnPhoto()">Remove</button></div>' +

        '<p id="tryon-status" class="tryon-status" aria-live="polite">Upload a photo to begin.</p><div class="tryon-privacy">' +
        icon('shield') +
        ' <span><strong>Private by design.</strong> Your photo is rendered locally and never sent to a server or saved to local storage.</span></div></section>' +

        '<aside class="tryon-controls"><section class="panel"><span class="eyebrow">SELECTED FROM YOUR BAG</span><div class="tryon-selected">' +
        photo(product.img) +
        '<div><h3>' +
        esc(product.name) +
        '</h3><p class="muted">' +
        esc(product.color) +
        ' / Size ' +
        esc(entry.size) +
        '</p><strong>' +
        money(product.price) +
        '</strong></div></div><h3>Switch garment</h3><div class="tryon-items">' +

        items.map(c => {
            const p = products.find(x => x.id === c.id);
            const active = c.id === entry.id && c.size === entry.size;

            return '<button type="button" aria-pressed="' +
                active +
                '" class="tryon-item ' +
                (active ? 'active' : '') +
                '" onclick="tryOnChoose(' +
                c.id +
                ',\'' +
                c.size +
                '\')">' +
                photo(p.img) +
                '<span>' +
                esc(p.name) +
                '<small>' +
                esc(c.size) +
                ' · ' +
                esc(p.color) +
                '</small></span>' +
                (active ? icon('check') : '') +
                '</button>';
        }).join('') +

        '</div></section>' +

        '<section class="panel" id="tryon-adjustments"><div class="row between"><h3>Adjust position & scale</h3><button class="text-button" onclick="resetTryOnPose()">Reset</button></div><p class="muted">Drag the garment on your photo or use the sliders for a better match.</p>' +

        tryOnSlider('x', 'Horizontal position', tryOnState.x, 0, 100, 1, '%') +
        tryOnSlider('y', 'Vertical position', tryOnState.y, 0, 100, 1, '%') +
        tryOnSlider('width', 'Garment scale', tryOnState.width, 15, 150, 1, '%') +
        tryOnSlider('rotation', 'Rotation', tryOnState.rotation, -45, 45, 1, '°') +
        tryOnSlider('opacity', 'Opacity', tryOnState.opacity, 20, 100, 1, '%') +

        '<div class="tryon-actions"><button class="primary" id="tryon-download" onclick="downloadTryOn()" disabled>Save preview image</button><button class="secondary" onclick="checkout()">Continue to checkout</button></div></section>' +

        '<div class="note">This is a manual styling simulation using illustrative garment cutouts. It does not recreate realistic fabric drape, accurately predict body fit or replace size measurements.</div></aside></div>';
}

function refreshTryOnStage() {
    const canvas = document.getElementById('tryon-canvas');

    if (!canvas) {
        return;
    }

    const has = !!tryOnState.photo;

    document.getElementById('tryon-placeholder').hidden = has;
    canvas.hidden = !has;
    document.getElementById('tryon-stage-badge').hidden = !has;

    document.getElementById('tryon-compare').style.display = has ? 'flex' : 'none';
    document.getElementById('tryon-change').style.display = has ? 'inline-flex' : 'none';
    document.getElementById('tryon-remove').style.display = has ? 'inline-block' : 'none';

    document.getElementById('tryon-download').disabled =
        !has || !tryOnState.sprite;

    document.querySelectorAll(
        '#tryon-adjustments input[type=range]'
    ).forEach(i => {
        i.disabled = !has;
    });

    if (has) {
        const p = tryOnState.photo;

        const scale = Math.min(
            1,
            1000 / Math.max(p.naturalWidth, p.naturalHeight)
        );

        canvas.width = Math.max(
            1,
            Math.round(p.naturalWidth * scale)
        );

        canvas.height = Math.max(
            1,
            Math.round(p.naturalHeight * scale)
        );
    }

    syncTryOnInputs();
    paintTryOn();
}

function initTryOnUI() {
    const canvas = document.getElementById('tryon-canvas');

    if (!canvas) {
        return;
    }

    canvas.addEventListener('pointerdown', e => {
        if (
            !tryOnState.photo ||
            tryOnState.before ||
            !tryOnState.sprite
        ) {
            return;
        }

        const r = canvas.getBoundingClientRect();

        if (!r.width || !r.height) {
            return;
        }

        tryOnState.drag = {
            id: e.pointerId,
            dx: tryOnState.x - (e.clientX - r.left) / r.width * 100,
            dy: tryOnState.y - (e.clientY - r.top) / r.height * 100
        };

        canvas.setPointerCapture(e.pointerId);
        e.preventDefault();
    });

    canvas.addEventListener('pointermove', e => {
        if (
            !tryOnState.drag ||
            tryOnState.drag.id !== e.pointerId
        ) {
            return;
        }

        const r = canvas.getBoundingClientRect();

        if (!r.width || !r.height) {
            return;
        }

        tryOnState.x = Math.round(
            Math.max(
                0,
                Math.min(
                    100,
                    (e.clientX - r.left) / r.width * 100 +
                    tryOnState.drag.dx
                )
            )
        );

        tryOnState.y = Math.round(
            Math.max(
                0,
                Math.min(
                    100,
                    (e.clientY - r.top) / r.height * 100 +
                    tryOnState.drag.dy
                )
            )
        );

        syncTryOnInputs();
        paintTryOn();
        e.preventDefault();
    });

    const end = e => {
        if (tryOnState.drag?.id === e.pointerId) {
            tryOnState.drag = null;
        }
    };

    canvas.addEventListener('pointerup', end);
    canvas.addEventListener('pointercancel', end);
    canvas.addEventListener('lostpointercapture', end);

    refreshTryOnStage();
    loadTryOnSprite();
}

function loadTryOnSprite() {
    if (tryOnState.sprite || tryOnState.spritePromise) {
        return;
    }

    tryOnState.spritePromise = new Promise((resolve, reject) => {
        const im = new Image();

        im.onload = () => resolve(im);

        im.onerror = () => {
            reject(new Error('Garment asset not found'));
        };

        const staticUrl = window.AUVRIVA_STATIC_URL || '/static/';

        im.src = staticUrl + 'assets/tryon-garments.webp';
    })
        .then(im => {
            tryOnState.sprite = im;
            tryOnState.crops = computeGarmentCrops(im);
            refreshTryOnStage();
        })
        .catch(() => {
            tryOnState.spritePromise = null;

            const status = document.getElementById('tryon-status');

            if (status) {
                status.textContent =
                    'Garment preview could not load. Check static/assets/tryon-garments.webp and retry.';
            }
        });
}

function computeGarmentCrops(im) {
    const c = document.createElement('canvas');

    c.width = im.naturalWidth;
    c.height = im.naturalHeight;

    const ctx = c.getContext('2d', {
        willReadFrequently: true
    });

    ctx.drawImage(im, 0, 0);

    const { data } = ctx.getImageData(
        0,
        0,
        c.width,
        c.height
    );

    const crops = {};

    for (let idx = 0; idx < 6; idx++) {
        const col = idx % 3;
        const row = Math.floor(idx / 3);

        const x0 = Math.round(col * c.width / 3);
        const x1 = Math.round((col + 1) * c.width / 3);

        const y0 = Math.round(row * c.height / 2);
        const y1 = Math.round((row + 1) * c.height / 2);

        let minX = x1;
        let minY = y1;
        let maxX = x0;
        let maxY = y0;

        for (let y = y0; y < y1; y++) {
            for (let x = x0; x < x1; x++) {
                if (data[(y * c.width + x) * 4 + 3] > 40) {
                    minX = Math.min(minX, x);
                    minY = Math.min(minY, y);
                    maxX = Math.max(maxX, x);
                    maxY = Math.max(maxY, y);
                }
            }
        }

        if (maxX > minX && maxY > minY) {
            crops[idx] = [
                minX,
                minY,
                maxX - minX + 1,
                maxY - minY + 1
            ];
        } else {
            crops[idx] = [
                x0,
                y0,
                x1 - x0,
                y1 - y0
            ];
        }
    }

    return crops;
}

function loadTryOnPhoto(input) {
    if (role !== 'customer') {
        return;
    }

    const file = input.files?.[0];

    if (!file) {
        return;
    }

    if (
        !['image/jpeg', 'image/png', 'image/webp'].includes(file.type) &&
        !(file.type === '' && /\.(jpe?g|png|webp)$/i.test(file.name))
    ) {
        toast('Choose a JPG, PNG or WebP image.');
        input.value = '';
        return;
    }

    if (file.size > 15 * 1024 * 1024) {
        toast('Choose a photo smaller than 15 MB.');
        input.value = '';
        return;
    }

    clearTryOnPhoto(false);

    const epoch = tryOnState.photoEpoch;

    tryOnState.loadingPhoto = true;

    const url = URL.createObjectURL(file);

    tryOnState.photoUrl = url;

    const im = new Image();

    const status = document.getElementById('tryon-status');

    if (status) {
        status.textContent = 'Preparing your local photo…';
    }

    im.onload = () => {
        if (
            epoch !== tryOnState.photoEpoch ||
            role !== 'customer'
        ) {
            URL.revokeObjectURL(url);
            return;
        }

        URL.revokeObjectURL(url);

        tryOnState.photoUrl = null;
        tryOnState.photo = im;
        tryOnState.loadingPhoto = false;
        tryOnState.before = false;

        resetTryOnPose(false);
        refreshTryOnStage();
        loadTryOnSprite();

        toast('Photo loaded. Drag or adjust the garment to match.');
    };

    im.onerror = () => {
        URL.revokeObjectURL(url);

        if (epoch !== tryOnState.photoEpoch) {
            return;
        }

        tryOnState.photoUrl = null;
        tryOnState.loadingPhoto = false;
        tryOnState.photo = null;

        input.value = '';

        refreshTryOnStage();

        toast('Unable to open this image. Try another JPG or PNG.');
    };

    im.src = url;
}

function tryOnAdjust(name, value) {
    if (!['x', 'y', 'width', 'rotation', 'opacity'].includes(name)) {
        return;
    }

    tryOnState[name] = Number(value);
    tryOnState.before = false;

    syncTryOnInputs();
    paintTryOn();
}

function syncTryOnInputs() {
    for (const name of [
        'x',
        'y',
        'width',
        'rotation',
        'opacity'
    ]) {
        const field = document.getElementById('tryon-' + name);
        const out = document.getElementById('tryon-' + name + '-val');

        if (field) {
            field.value = tryOnState[name];
        }

        if (out) {
            out.textContent =
                tryOnState[name] +
                (name === 'rotation' ? '°' : '%');
        }
    }

    const before = document.getElementById('tryon-before');
    const after = document.getElementById('tryon-after');

    before?.classList.toggle(
        'tryon-toggle-on',
        tryOnState.before
    );

    after?.classList.toggle(
        'tryon-toggle-on',
        !tryOnState.before
    );

    before?.setAttribute(
        'aria-pressed',
        String(tryOnState.before)
    );

    after?.setAttribute(
        'aria-pressed',
        String(!tryOnState.before)
    );

    const badge = document.getElementById('tryon-stage-badge');

    if (badge) {
        badge.textContent = tryOnState.before
            ? 'Original photo'
            : 'Approximate preview';
    }
}

function tryOnCompare(before) {
    if (!tryOnState.photo) {
        return;
    }

    tryOnState.before = before;

    syncTryOnInputs();
    paintTryOn();
}

function paintTryOn() {
    const canvas = document.getElementById('tryon-canvas');
    const status = document.getElementById('tryon-status');

    if (!canvas || !status) {
        return;
    }

    if (!tryOnState.photo) {
        status.textContent = tryOnState.loadingPhoto
            ? 'Preparing your local photo…'
            : 'Upload a photo to begin.';

        return;
    }

    const ctx = canvas.getContext('2d');

    ctx.clearRect(0, 0, canvas.width, canvas.height);

    ctx.drawImage(
        tryOnState.photo,
        0,
        0,
        canvas.width,
        canvas.height
    );

    const sprite = tryOnState.sprite;

    const crop = tryOnState.crops[
        tryOnTiles[tryOnState.itemId]
    ];

    if (sprite && crop && !tryOnState.before) {
        const w = canvas.width * tryOnState.width / 100;
        const h = w * crop[3] / crop[2];

        ctx.save();

        ctx.translate(
            canvas.width * tryOnState.x / 100,
            canvas.height * tryOnState.y / 100
        );

        ctx.rotate(
            tryOnState.rotation * Math.PI / 180
        );

        ctx.globalAlpha = tryOnState.opacity / 100;

        ctx.drawImage(
            sprite,
            ...crop,
            -w / 2,
            -h / 2,
            w,
            h
        );

        ctx.restore();
    }

    status.textContent = !sprite
        ? 'Loading garment visual…'
        : tryOnState.before
            ? 'Original photo · select With outfit to compare.'
            : 'Preview ready · drag the garment or fine-tune the sliders.';
}

function downloadTryOn() {
    if (
        role !== 'customer' ||
        !tryOnState.photo ||
        !tryOnState.sprite
    ) {
        return;
    }

    const prev = tryOnState.before;

    tryOnState.before = false;

    paintTryOn();

    const canvas = document.getElementById('tryon-canvas');

    canvas.toBlob(blob => {
        if (!blob) {
            return;
        }

        const a = document.createElement('a');
        const url = URL.createObjectURL(blob);

        a.href = url;
        a.download = 'AUVRIVA-style-preview.png';

        a.click();

        setTimeout(() => {
            URL.revokeObjectURL(url);
        }, 1500);
    }, 'image/png');

    tryOnState.before = prev;

    paintTryOn();
    syncTryOnInputs();

    toast('Preview image saved locally.');
}
