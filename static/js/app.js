// === Edit Ingredient Modal ===
function editIngredient(id, name, quantity, unit, category, expires) {
    const modal = document.getElementById('editModal');
    const form = document.getElementById('editForm');
    if (!modal || !form) return;

    form.action = `/ingredients/${id}/edit`;
    document.getElementById('edit-name').value = name;
    document.getElementById('edit-quantity').value = quantity;
    document.getElementById('edit-unit').value = unit;
    document.getElementById('edit-category').value = category;
    document.getElementById('edit-expires').value = expires;
    modal.style.display = 'flex';
}

function closeEditModal() {
    const modal = document.getElementById('editModal');
    if (modal) modal.style.display = 'none';
}

// Close modal on backdrop click
document.addEventListener('click', (e) => {
    const modal = document.getElementById('editModal');
    if (modal && e.target === modal) {
        closeEditModal();
    }
});

// === Upload Preview ===
document.addEventListener('DOMContentLoaded', () => {
    const photoInput = document.getElementById('photoInput');
    const preview = document.getElementById('imagePreview');
    const placeholder = document.getElementById('uploadPlaceholder');

    if (photoInput && preview) {
        photoInput.addEventListener('change', (e) => {
            const file = e.target.files[0];
            if (file) {
                const reader = new FileReader();
                reader.onload = (ev) => {
                    preview.src = ev.target.result;
                    preview.style.display = 'block';
                    if (placeholder) placeholder.style.display = 'none';
                };
                reader.readAsDataURL(file);
            }
        });
    }

    // Auto-dismiss flash messages
    document.querySelectorAll('.flash').forEach((el) => {
        setTimeout(() => {
            el.style.opacity = '0';
            el.style.transition = 'opacity 0.3s';
            setTimeout(() => el.remove(), 300);
        }, 4000);
    });
});

// === Confirm Page: Toggle All ===
function toggleAll(checked) {
    document.querySelectorAll('input[name="selected"]').forEach((cb) => {
        cb.checked = checked;
    });
}
