const form = document.getElementById('predict-form');
const input = document.getElementById('image-input');
const preview = document.getElementById('image-preview');
const predictBtn = document.getElementById('predict-btn');
const previewPlaceholder = document.querySelector('.preview-placeholder');
const resultBox = document.getElementById('result');

const cropEl = document.getElementById('crop-name');
const diseaseEl = document.getElementById('disease-name');
const confidenceEl = document.getElementById('confidence');
const messageEl = document.getElementById('message');

input.addEventListener('change', () => {
  const file = input.files[0];
  if (!file) {
    preview.style.display = 'none';
    return;
  }
  const reader = new FileReader();
  reader.onload = (event) => {
    preview.src = event.target.result;
    preview.style.display = 'block';
    preview.style.animation = 'none';
    // Trigger browser reflow so the animation can run repeatedly.
    preview.getBoundingClientRect();
    preview.style.animation = 'popIn 320ms ease';
    if (previewPlaceholder) {
      previewPlaceholder.style.display = 'none';
    }
  };
  reader.readAsDataURL(file);
});

form.addEventListener('submit', async (event) => {
  event.preventDefault();

  const file = input.files[0];
  if (!file) {
    alert('Please select an image first.');
    return;
  }

  const formData = new FormData();
  formData.append('file', file);

  if (predictBtn) {
    predictBtn.disabled = true;
    predictBtn.textContent = 'Analyzing...';
  }

  try {
    const response = await fetch('/predict', {
      method: 'POST',
      body: formData,
    });

    const data = await response.json();

    if (!response.ok) {
      throw new Error(data.detail || 'Prediction failed');
    }

    cropEl.textContent = data.crop_name;
    diseaseEl.textContent = data.disease_name;
    confidenceEl.textContent = `${(data.confidence * 100).toFixed(2)}%`;
    messageEl.textContent = data.message;
    messageEl.className = data.uncertain ? 'warning-text' : 'ok-text';

    resultBox.classList.remove('hidden');
    resultBox.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  } catch (error) {
    alert(`Error: ${error.message}`);
  } finally {
    if (predictBtn) {
      predictBtn.disabled = false;
      predictBtn.textContent = 'Predict Disease';
    }
  }
});
