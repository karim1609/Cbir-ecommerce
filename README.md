# 🛍️ CBIR E-Commerce Platform

### Content-Based Image Retrieval for E-Commerce

A full-stack e-commerce platform that allows users to search for products using images instead of traditional text-based queries.

The system uses **Deep Learning and Content-Based Image Retrieval (CBIR)** to analyze uploaded images, extract visual features using a pretrained **DINOv2 ViT-S/14 (`facebook/dinov2-small`)** Vision Transformer model, and retrieve visually similar products from the product catalog.

The application combines modern web development, computer vision, image retrieval, and containerization technologies.

---

## 📌 Table of Contents

1. [Overview](#-overview)
2. [Project Objectives](#-project-objectives)
3. [Main Features](#-main-features)
4. [Technology Stack](#-technology-stack)
5. [System Architecture](#-system-architecture)
6. [Project Structure](#-project-structure)
7. [CBIR Workflow](#-cbir-workflow)
8. [DINOv2 Feature Extraction](#-dinov2-feature-extraction)
9. [Similarity Calculation and Retrieval](#-similarity-calculation-and-retrieval)
10. [Database Design](#-database-design)
11. [Frontend and Backend Communication](#-frontend-and-backend-communication)
12. [API Endpoints](#-api-endpoints)
13. [Docker Environment](#-docker-environment)
14. [Installation and Setup](#-installation-and-setup)
15. [Testing and Evaluation](#-testing-and-evaluation)
16. [Development Roadmap](#-development-roadmap)
17. [Future Improvements](#-future-improvements)

---

## 📖 Overview

Traditional e-commerce platforms primarily rely on text-based search engines. Users must describe products using keywords, names, categories, or attributes.

However, users sometimes have a product image but do not know its exact name or description.

This project addresses that limitation through **Content-Based Image Retrieval (CBIR)**.

Users can upload an image of a product, and the system analyzes its visual content to identify and retrieve similar products from the catalog.

Unlike traditional CBIR approaches based exclusively on manually designed color, texture, and shape descriptors, this project uses a pretrained self-supervised Vision Transformer: **DINOv2 ViT-S/14 (`facebook/dinov2-small`)**.

DINOv2 extracts high-level visual representations from its **384-dimensional CLS token** (`outputs.last_hidden_state[:, 0, :]`). These L2-normalized embeddings are stored in PostgreSQL (`pgvector`) and compared using cosine similarity to identify visually similar products.

The platform combines:

- Full-stack e-commerce development.
- Deep learning and computer vision.
- Image feature extraction.
- Similarity computation and information retrieval.
- Docker-based development and deployment.

---

## 🎯 Project Objectives

The main objectives are:

1. Develop a complete e-commerce platform.
2. Implement image-based product search.
3. Use a pretrained DINOv2 ViT-S/14 (`facebook/dinov2-small`) model for visual feature extraction.
4. Validate and preprocess images using Pillow, OpenCV, and Hugging Face `AutoImageProcessor`.
5. Represent product images as L2-normalized 384-dimensional CLS-token embeddings.
6. Calculate cosine similarity between uploaded images and catalog embeddings.
7. Retrieve and rank the most visually similar products (default `TOP_K = 5`).
8. Provide a responsive and intuitive user interface.
9. Store application data and 384-D vector embeddings using PostgreSQL + `pgvector`.
10. Deploy the application using Docker and Docker Compose.
11. Evaluate the retrieval system using information retrieval metrics.

---

## ✨ Main Features

### E-Commerce Features

- User registration and authentication.
- User profile management.
- Product catalog.
- Product categories.
- Product details.
- Shopping cart.
- Order management.
- Product image management.
- Product administration.

### CBIR Features

- Upload an image to search for similar products.
- Image validation and preprocessing.
- Deep feature extraction using DINOv2 ViT-S/14 (`facebook/dinov2-small`).
- L2-normalized 384-D CLS-token embedding generation.
- Persistent vector storage in PostgreSQL (`pgvector` `vector(384)`).
- Image similarity calculation.
- Ranking of retrieved products.
- Display of visually similar products.
- Optional filtering by category and price.

### Administration

- Django administration dashboard.
- Manage users and products.
- Manage categories.
- Manage product images.
- Manage orders.
- Manage catalog data used by the retrieval system.

---

## 🛠️ Technology Stack

### Frontend

| Technology | Purpose |
|---|---|
| React | User interface |
| TypeScript | Type safety |
| Vite | Development and build tool |
| Axios | HTTP communication with Django |
| Bootstrap / CSS | Responsive interface styling |

### Backend

| Technology | Purpose |
|---|---|
| Python | Main programming language |
| Django | Backend framework and business logic |
| Django REST Framework | REST API development |
| Django ORM | Database operations |
| Pillow | Image validation, loading, EXIF normalization, and RGB conversion |
| OpenCV (`opencv-python-headless`) | Secondary raster integrity verification |
| NumPy | L2 vector normalization and cosine similarity fallback |
| `pgvector` | PostgreSQL vector storage and database-side cosine similarity |

### Computer Vision and Deep Learning

| Technology | Purpose |
|---|---|
| PyTorch | Deep learning inference runtime (GPU CUDA / CPU fallback) |
| Hugging Face Transformers | `AutoImageProcessor` & `AutoModel` loading for `facebook/dinov2-small` |
| DINOv2 ViT-S/14 | Pretrained self-supervised Vision Transformer feature extractor |
| Pillow & OpenCV | Image validation and RGB preprocessing |
| NumPy | Vector normalization and similarity calculations |

**Selected feature extraction model: DINOv2 ViT-S/14 (`facebook/dinov2-small`)**

DINOv2 ViT-S/14 is used as a frozen pretrained feature extractor loaded once per backend process. Inference runs inside `torch.inference_mode()`, extracting the **384-dimensional CLS token** (`outputs.last_hidden_state[:, 0, :]`) and L2-normalizing it for cosine similarity retrieval.

### Database

| Technology | Purpose |
|---|---|
| PostgreSQL 17 + `pgvector` | Relational database and `vector(384)` similarity queries |
| Django Migrations | Schema and `pgvector` extension management |

### DevOps and Development Tools

| Technology | Purpose |
|---|---|
| Docker | Containerization |
| Docker Compose | Multi-container orchestration |
| Git | Version control |
| GitHub | Source code management |

---

## 🏗️ System Architecture

The application follows a client-server architecture.

React is responsible for the presentation layer, while Django implements the backend business logic and the core CBIR functionality.

```text
                       USER
                         |
                         v
               REACT + TYPESCRIPT
                    FRONTEND
                         |
                         |
                   HTTP / REST API
                  JSON / FormData
                         |
                         v
                DJANGO REST FRAMEWORK
                     BACKEND
                         |
             +-----------+-----------+
             |           |           |
             v           v           v
           USERS      PRODUCTS     SEARCH
             |           |           |
             |           |           v
             |           |     IMAGE PROCESSING
             |           |           |
             |           |           v
             |           |     PILLOW / PROCESSOR
             |           |           |
             |           |           v
             |           |     DINOV2 ViT-S/14
             |           |    (CLS Token 384-D)
             |           |           |
             |           |           v
             |           |    L2-NORMALIZED VECTOR
             |           |           |
             |           |           v
             |           |   PGVECTOR SIMILARITY
             |           |           |
             +-----------+-----------+
                         |
                         v
                     DJANGO ORM
                         |
                         v
                     POSTGRESQL
```

### Architecture Responsibilities

**Frontend — React + TypeScript**

- Display the user interface.
- Handle user interactions.
- Display products and categories.
- Upload images for visual search.
- Send HTTP requests to Django.
- Display retrieved products and similarity scores.
- Handle shopping cart and checkout interfaces.

**Backend — Django + Django REST Framework**

- Handle business logic.
- Authenticate users.
- Manage products and orders.
- Receive and validate uploaded images.
- Execute the CBIR pipeline.
- Run inference with DINOv2 ViT-S/14 (`facebook/dinov2-small`).
- Calculate cosine similarity via PostgreSQL `pgvector` (with NumPy fallback).
- Retrieve and rank matching products (`TOP_K = 5` by default).
- Return results through REST API responses.

**Image Processing — DINOv2 + AutoImageProcessor + Pillow**

- Validate uploaded and catalogue images.
- Convert RGB, grayscale, and RGBA images consistently to RGB.
- Extract 384-dimensional CLS-token embeddings using `facebook/dinov2-small`.
- L2-normalize vectors for cosine similarity search.

**Database — PostgreSQL + pgvector**

- Store user information, products, categories, orders, and image metadata.
- Store extracted 384-D embeddings in `ImageFeature` (`vector(384)`).

---

## 📂 Project Structure

The following is the target organization of the project:

```text
cbir-ecommerce/
│
├── backend/
│   │
│   ├── config/
│   │   ├── __init__.py
│   │   ├── settings.py
│   │   ├── urls.py
│   │   ├── asgi.py
│   │   └── wsgi.py
│   │
│   ├── apps/
│   │   ├── __init__.py
│   │   │
│   │   ├── users/
│   │   │   ├── models.py
│   │   │   ├── serializers.py
│   │   │   ├── views.py
│   │   │   ├── urls.py
│   │   │   └── admin.py
│   │   │
│   │   ├── products/
│   │   │   ├── models.py
│   │   │   ├── serializers.py
│   │   │   ├── views.py
│   │   │   ├── urls.py
│   │   │   └── admin.py
│   │   │
│   │   ├── categories/
│   │   ├── cart/
│   │   ├── orders/
│   │   │
│   │   ├── search/
│   │   │   ├── views.py
│   │   │   ├── serializers.py
│   │   │   └── urls.py
│   │   │
│   │   └── image_processing/
│   │       ├── services/
│   │       │   ├── __init__.py
│   │       │   ├── preprocessing.py
│   │       │   ├── feature_extractor.py
│   │       │   ├── similarity.py
│   │       │   └── retrieval.py
│   │       │
│   │       └── apps.py
│   │
│   ├── media/
│   ├── static/
│   ├── manage.py
│   ├── requirements.txt
│   └── Dockerfile
│
├── frontend/
│   ├── public/
│   │
│   ├── src/
│   │   ├── assets/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── layouts/
│   │   ├── services/
│   │   │   └── api.ts
│   │   ├── hooks/
│   │   ├── context/
│   │   ├── types/
│   │   ├── utils/
│   │   ├── App.tsx
│   │   └── main.tsx
│   │
│   ├── package.json
│   ├── vite.config.ts
│   ├── tsconfig.json
│   └── Dockerfile
│
├── database/
│   └── init/
│
├── docker/
│
├── docs/
│   ├── architecture/
│   └── diagrams/
│
├── docker-compose.yml
├── .env
├── .env.example
├── .gitignore
└── README.md
```

### Backend Applications

| Application | Responsibility |
|---|---|
| `users` | Authentication and user profiles |
| `products` | Product CRUD and image management |
| `categories` | Product categorization |
| `cart` | Shopping cart management |
| `orders` | Order processing |
| `search` | Image-based search API endpoints |
| `image_processing` | Image validation, DINOv2 feature extraction, `ImageFeature` model, indexing & retrieval |

### Image Processing Services

| File | Responsibility |
|---|---|
| `preprocessing.py` | Validate uploads, convert RGB/grayscale/RGBA, wrap DINOv2 `AutoImageProcessor` |
| `feature_extractor.py` | Singleton loader for `facebook/dinov2-small` (GPU/CPU), 384-D CLS extraction & L2 norm |
| `similarity.py` | Vector L2 normalization and cosine similarity utilities |
| `retrieval.py` | Top-K retrieval via PostgreSQL `pgvector` `CosineDistance` with NumPy fallback |
| `indexing.py` | Single & batched catalogue image indexing + checksum deduplication |

The CBIR engine is implemented inside Django as a dedicated application. React does not execute the deep learning model; it sends images to Django and displays the returned results.

---

## 🖼️ CBIR Workflow

The core functionality of this project is Content-Based Image Retrieval.

The retrieval process consists of two main stages:

1. Catalog indexing: extracting and storing features for product images.
2. Query retrieval: extracting features from a user-uploaded image and comparing them with the catalog.

### Stage 1 — Product Catalog Indexing

Before searching, the system must prepare the product catalog.

**1. Product Image Collection**

Product images are uploaded and associated with their corresponding products.

**2. Image Preprocessing**

Each image passes through the shared `ImagePreprocessor` and official DINOv2 `AutoImageProcessor`:

- Validate image format (JPEG, PNG, WebP) and check file integrity.
- Normalize EXIF orientation and convert RGB, grayscale, and RGBA (white background composite) cleanly to RGB.
- Apply `AutoImageProcessor.from_pretrained("facebook/dinov2-small")` for official resizing, center cropping, and ImageNet normalization.

**3. Feature Extraction**

The processed image tensor is passed through pretrained **DINOv2 ViT-S/14 (`facebook/dinov2-small`)** inside `torch.inference_mode()`.

The CLS token embedding (`outputs.last_hidden_state[:, 0, :]`) produces a **384-dimensional feature vector**, which is L2-normalized.

**4. Feature Storage**

The normalized 384-D embedding is saved in PostgreSQL (`image_processing_imagefeature`, `vector(384)`) alongside `model_id`, `embedding_dim`, `preprocessing_version`, `image_checksum`, and `extracted_at`.

To index existing catalogue images in batches:

```bash
docker compose exec backend python manage.py index_product_images
# Or rebuild all embeddings from scratch:
docker compose exec backend python manage.py index_product_images --rebuild
```

### Stage 2 — User Image Retrieval

**1. Image Upload**

The user uploads an image through the React interface (`POST /api/search/image/` using `multipart/form-data`).

**2. Image Preprocessing**

Django validates and prepares the uploaded image using the exact same `ImagePreprocessor` + DINOv2 `AutoImageProcessor` pipeline used for catalog images.

**3. Feature Extraction**

The process-wide singleton `DINOv2FeatureExtractor` extracts the query image's L2-normalized 384-dimensional CLS-token embedding.

**4. Similarity Calculation**

PostgreSQL `pgvector` computes `CosineDistance` against stored catalog embeddings (with automatic NumPy cosine similarity fallback if needed).

**5. Ranking**

Distinct active products are deduplicated and ranked in descending order of cosine similarity (`TOP_K = 5` by default).

**6. Result Visualization**

Django returns query image metadata, similarity scores, rankings, and product details to React.

---

## 🧠 DINOv2 Feature Extraction

**DINOv2 ViT-S/14 (`facebook/dinov2-small`)** is a self-supervised Vision Transformer trained by Meta AI Research. Unlike supervised CNN classifiers, DINOv2 learns fine-grained visual geometry, texture, shape, and semantic correspondence without task-specific label bias.

### Why DINOv2 ViT-S/14?

- Strong zero-shot visual similarity retrieval performance across diverse e-commerce categories.
- Compact **384-dimensional** embeddings (over 5× smaller and faster to store/index than 2048-D vectors).
- Official `AutoImageProcessor` and `AutoModel` integration via Hugging Face Transformers.
- Runs efficiently on both NVIDIA GPUs (CUDA) and standard CPUs with automatic device fallback.

### Feature Extraction Architecture

```text
             INPUT IMAGE
                  |
                  v
   PILLOW VALIDATION & RGB CONVERSION
                  |
                  v
    DINOv2 AutoImageProcessor
   (Official Resize/Crop/Normalize)
                  |
                  v
        DINOv2 ViT-S/14 Model
      (facebook/dinov2-small)
                  |
                  v
    CLS TOKEN: last_hidden_state[:, 0, :]
                  |
                  v
     L2-NORMALIZED 384-D VECTOR
                  |
                  v
   PGVECTOR COSINE SIMILARITY SEARCH
```

### Feature Vector Shape & Normalization

```python
with torch.inference_mode():
    outputs = model(**inputs)
    cls_embedding = outputs.last_hidden_state[:, 0, :]

# Converted to float32 NumPy array and L2-normalized:
# Expected shape: (384,), norm: 1.0
```

---

## 📐 Similarity Calculation and Retrieval

After extracting feature vectors, the system needs to compare them.

Each product image is represented by an L2-normalized **384-dimensional** DINOv2 vector.

The uploaded query image also produces a vector with the same dimensions.

### Cosine Similarity

Cosine similarity measures the angle between two vectors.

It is suitable for comparing image feature representations.

\[
\operatorname{similarity}(A,B)=
\frac{A\cdot B}{\|A\|\|B\|}
\]

Where:

- \(A\) is the query image feature vector.
- \(B\) is a product image feature vector.
- \(A \cdot B\) is their dot product.
- \(\|A\|\) and \(\|B\|\) are their vector magnitudes.

A higher cosine similarity generally indicates more similar feature representations.

### Other Possible Metrics

| Metric | Description |
|---|---|
| Cosine Similarity | Measures the angle between vectors |
| Euclidean Distance | Measures straight-line distance |
| Manhattan Distance | Measures absolute coordinate differences |

Cosine similarity will be the initial comparison method. Other metrics can be tested during evaluation.

### Retrieval Process

```text
UPLOADED IMAGE
       |
       v
 DINOv2 ViT-S/14
       |
       v
 384-D QUERY VECTOR
       |
       v
PGVECTOR COSINE SEARCH
  (CATALOG VECTORS)
       |
       v
 SIMILARITY SCORES
       |
       v
   SORT RESULTS
       |
       v
    TOP 5 MATCHES
```

The retrieval implementation returns the top 5 (`TOP_K = 5`) most visually similar distinct products by default.

---

## 🗄️ Database Design

PostgreSQL will be used as the main relational database.

Django ORM will manage database models, relationships, queries and migrations.

### Main Entities

| Entity | Description |
|---|---|
| User | Platform users |
| Product | Products available for purchase |
| Category | Product classifications |
| ProductImage | Images associated with products |
| ImageFeature | Extracted 384-D DINOv2 CLS-token feature vectors (`vector(384)`) |
| Cart | User shopping cart |
| CartItem | Products and quantities inside a cart |
| Order | Customer orders |
| OrderItem | Products included in orders |

### ImageFeature

The `ImageFeature` entity (`apps.image_processing.models.ImageFeature`) associates each `ProductImage` with its extracted 384-D DINOv2 feature vector stored via `pgvector`.

| Attribute | Description |
|---|---|
| `id` | Feature record identifier |
| `product_image` | One-to-one reference to `products.ProductImage` |
| `embedding` | L2-normalized `vector(384)` (`pgvector.django.VectorField`) |
| `model_id` | Feature extraction model ID (`facebook/dinov2-small`) |
| `embedding_dim` | Embedding dimension (`384`) |
| `preprocessing_version` | Preprocessing pipeline version tag |
| `image_checksum` | SHA-256 digest of image bytes to skip unchanged re-indexing |
| `extracted_at` | Extraction timestamp |

### Simplified Relationships

```text
USER
 |
 +---- CART
 |       |
 |       +---- CART_ITEM
 |
 +---- ORDER
         |
         +---- ORDER_ITEM

CATEGORY
   |
   +---- PRODUCT
             |
             +---- PRODUCT_IMAGE
                       |
                       +---- IMAGE_FEATURE
```

A product can have multiple images, and each product image can have its own extracted feature representation.

---

## 🔌 Frontend and Backend Communication

React communicates with Django through REST API endpoints implemented using Django REST Framework.

The communication uses HTTP requests.

### HTTP Methods

| Method | Purpose |
|---|---|
| GET | Retrieve information |
| POST | Create resources and upload images |
| PUT | Replace an existing resource |
| PATCH | Partially update a resource |
| DELETE | Delete resources |

### Example: Product API Response

```json
[
    {
        "id": 1,
        "name": "Nike Shoes",
        "price": "120.00",
        "image": "/media/products/nike.jpg"
    }
]
```

### Example: Image Search Request

```text
POST /api/search/image/

Content-Type: multipart/form-data

image: uploaded_image.jpg
```

React sends the image using FormData.

Django receives the file, executes the CBIR pipeline, and returns the matching products.

### Example: Image Search Response

```json
{
    "model": "facebook/dinov2-small",
    "embedding_dim": 384,
    "search_time": 0.042,
    "count": 2,
    "query_image": {
        "filename": "query.jpg",
        "format": "JPEG",
        "width": 640,
        "height": 640,
        "size_bytes": 41280
    },
    "results": [
        {
            "rank": 1,
            "product_id": 1,
            "name": "Nike Shoes",
            "slug": "nike-shoes-1",
            "price": "120.00",
            "image": "http://localhost:8000/media/products/1/nike.jpg",
            "image_url": "http://localhost:8000/media/products/1/nike.jpg",
            "similarity": 0.9412,
            "similarity_score": 0.9412
        }
    ]
}
```

*The scores above are illustrative examples, not measured results.*

### Example React Communication

```typescript
const searchProducts = async (image: File) => {
    const formData = new FormData();

    formData.append("image", image);

    const response = await axios.post(
        `${import.meta.env.VITE_API_URL}/search/image/`,
        formData
    );

    return response.data;
};
```

### Communication Architecture

```text
USER
 |
 v
REACT FRONTEND
 |
 | POST image using FormData
 v
DJANGO REST API
 |
 | Execute CBIR pipeline
 v
DINOV2 + PGVECTOR SIMILARITY SEARCH
 |
 | Retrieve matching products
 v
DJANGO REST API
 |
 | Return JSON
 v
REACT FRONTEND
 |
 v
DISPLAY RESULTS
```

The frontend is responsible for displaying results. The backend is responsible for executing the actual retrieval algorithm.

CORS will be configured in Django to allow requests from the React development server.

---

## 🐳 Docker Environment

Docker Compose will manage the application's services.

### Planned Containers

| Container / Service | Technology | Port |
|---|---|---|
| frontend | React + Vite | 5173 |
| backend | Django + Python | 8000 |
| db | PostgreSQL | 5432 |

### Container Communication

```text
              BROWSER
                 |
          +------+------+
          |             |
          v             v
    REACT FRONTEND   DJANGO API
    localhost:5173   localhost:8000
                         |
                         |
                   Docker Network
                         |
                         v
                    PostgreSQL
                      db:5432
```

Important networking details:

- The browser accesses React through `localhost:5173`.
- The browser accesses Django through `localhost:8000`.
- Django connects to PostgreSQL using the Docker Compose service name `db` and port `5432`.
- React browser requests must use an address accessible to the browser, such as `http://localhost:8000/api`.
- Docker service hostnames such as `backend` and `db` are used for container-to-container communication, not directly by the user's browser.

### Persistent Storage

Docker volumes preserve:

- PostgreSQL database data and `pgvector` embeddings (`postgres_data`).
- Uploaded product images (`media_data`).
- Hugging Face DINOv2 model cache (`hf_cache` mounted at `/root/.cache/huggingface`), avoiding model re-downloads across rebuilds.

### CPU & Optional NVIDIA GPU Acceleration

By default, `docker-compose.yml` runs safely on **CPU or auto-detected CUDA** (`CBIR_DEVICE=auto`):

```bash
docker compose up -d --build
```

If your host supports Docker NVIDIA GPU passthrough (e.g., Docker Desktop + WSL2 with an RTX 3050 GPU), start with the optional GPU override file:

```bash
docker compose -f docker-compose.yml -f docker-compose.gpu.yml up -d --build
```

If CUDA is unavailable or `CBIR_DEVICE=cpu` is set, the backend falls back automatically to CPU evaluation mode.

---

## ⚙️ Installation and Setup

### Prerequisites

Install:

- Docker Desktop.
- Git.
- A code editor such as Visual Studio Code.

Node.js, Python and PostgreSQL do not need to be installed directly on Windows when using the Docker-based development environment.

### 1. Clone the Repository

```bash
git clone https://github.com/YOUR_USERNAME/cbir-ecommerce.git

cd cbir-ecommerce
```

### 2. Configure Environment Variables

Copy the example environment file.

PowerShell:

```powershell
Copy-Item .env.example .env
```

CMD:

```cmd
copy .env.example .env
```

Example configuration:

```env
# Django
DJANGO_DEBUG=True
DJANGO_SECRET_KEY=change-this-to-a-long-random-secret
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1,backend

# PostgreSQL
POSTGRES_DB=cbir_ecommerce
POSTGRES_USER=cbir_user
POSTGRES_PASSWORD=change-this-password
POSTGRES_HOST=db
POSTGRES_PORT=5432

# Frontend
VITE_API_URL=http://localhost:8000/api
```

Never commit real secrets or production credentials to GitHub.

### 3. Build and Start Containers

```bash
docker compose up -d --build
```

### 4. Apply Database Migrations

Apply the database schema and model definitions to the PostgreSQL container:

```bash
docker compose exec backend python manage.py migrate
```

### 5. Seed the Database & Media (Data Persistence)

To populate the catalog with categories, products, and local images for CBIR extraction, you have two options:

#### Option A — Fresh Seed & Image Download (Run Once)
Fetches catalog data from DummyJSON, creates all 24 categories, 194 products with `external_id`, and downloads physical images to the local media directory (`/app/media/products/`):

```bash
# Seed all 194 products with primary images for CBIR:
docker compose exec backend python manage.py seed_dummyjson --primary-only

# Or test with the first 10 products:
docker compose exec backend python manage.py seed_dummyjson --limit 10 --primary-only
```

> **Data Persistence in Docker:**
> - Database records persist in the `postgres_data` volume across container stops and restarts.
> - Downloaded product images persist in the `media_data` volume.

#### Option B — 100% Offline Restore from Local Fixture
If you already have the repository cloned with the included fixture (`initial_products.json`), you can restore the database records without any internet connection:

```bash
docker compose exec backend python manage.py loaddata initial_products.json
```

#### Exporting / Backing Up Data
To freeze your current database records into a fresh fixture file:

```bash
docker compose exec backend python manage.py dumpdata categories products --indent 2 -o /app/apps/products/fixtures/initial_products.json
```

### 6. Index Catalogue Images for DINOv2 Retrieval

Extract and store 384-D DINOv2 embeddings in PostgreSQL for all existing `ProductImage` rows:

```bash
docker compose exec backend python manage.py index_product_images
```

To rebuild all embeddings (e.g., after updating extraction strategy):

```bash
docker compose exec backend python manage.py index_product_images --rebuild
# or:
docker compose exec backend python manage.py rebuild_image_embeddings
```

### 7. Create a Django Administrator

Create a superuser to access the Django administration panel:

```bash
docker compose exec backend python manage.py createsuperuser
```

### 8. Verify Database Contents & Embeddings

To verify that the database, images, and 384-D embeddings are properly stored:

```bash
# Verify product, category, image, and DINOv2 embedding counts in PostgreSQL:
docker compose exec db psql -U cbir_user -d cbir_ecommerce -c "SELECT (SELECT count(*) FROM categories_category) as categories, (SELECT count(*) FROM products_product) as products, (SELECT count(*) FROM products_productimage) as images, (SELECT count(*) FROM image_processing_imagefeature) as features;"

# Verify image files on disk:
docker compose exec backend ls /app/media/products/
```

### 9. Access the Application

| Service | URL |
|---|---|
| React Frontend | http://localhost:5173 |
| Django Backend | http://localhost:8000 |
| Django Admin | http://localhost:8000/admin/ |
| API | http://localhost:8000/api/ |

*These commands assume that the Dockerfiles and Docker Compose services have been configured.*

---

## 🧪 Testing and Evaluation

The project will be tested at different levels.

Run Django backend unit and integration tests (uses mocked tensors by default for fast CI runs):

```bash
docker compose exec backend python manage.py test apps.image_processing apps.search
```

Run the real-model DINOv2 inference smoke test (`facebook/dinov2-small`):

```bash
docker compose exec -e RUN_DINOV2_SMOKE_TEST=1 backend python manage.py test apps.image_processing.tests.RealDINOv2SmokeTest
```

### CBIR Evaluation

The retrieval system will be evaluated using information retrieval metrics.

| Metric | Purpose |
|---|---|
| Precision@K | Measures the proportion of relevant results among the top K retrieved products |
| Recall@K | Measures the proportion of relevant products retrieved among all relevant products |
| Mean Average Precision (mAP) | Evaluates ranking quality across multiple queries |
| Search Execution Time | Measures retrieval performance |

The evaluation helps measure the effectiveness of DINOv2 ViT-S/14 CLS-token embeddings for visual product retrieval.

---

## 🚀 Development Roadmap

The project will be developed incrementally.

### Phase 1 — Project Setup

- [ ] Initialize Git repository.
- [ ] Create Django project.
- [ ] Initialize React + TypeScript using Vite.
- [ ] Configure Docker Compose.
- [ ] Configure PostgreSQL.
- [ ] Configure Django REST Framework.
- [ ] Configure CORS.
- [ ] Test React-to-Django communication.

### Phase 2 — E-Commerce Backend

- [ ] Create users application.
- [ ] Implement authentication.
- [ ] Create product models.
- [ ] Create category models.
- [ ] Implement product CRUD.
- [ ] Implement product image uploads.
- [ ] Implement cart functionality.
- [ ] Implement order management.

### Phase 3 — E-Commerce Frontend

- [ ] Design homepage.
- [ ] Create navigation and layouts.
- [ ] Build product listing page.
- [ ] Build product details page.
- [ ] Implement authentication pages.
- [ ] Implement shopping cart.
- [ ] Implement checkout interface.
- [ ] Build product administration interface.

### Phase 4 — CBIR Implementation

- [x] Configure PyTorch + Hugging Face Transformers environment.
- [x] Load pretrained DINOv2 ViT-S/14 (`facebook/dinov2-small`).
- [x] Implement official `AutoImageProcessor` + Pillow image preprocessing.
- [x] Implement 384-dimensional CLS-token extraction + L2 normalization.
- [x] Generate and store feature vectors in PostgreSQL (`pgvector` `vector(384)`).
- [x] Implement batch indexing command (`index_product_images` / `rebuild_image_embeddings`).
- [x] Implement cosine similarity and top-K retrieval (`TOP_K = 5`).
- [x] Create image search API endpoint (`POST /api/search/image/`).
- [x] Integrate real visual search API results into React.

### Phase 5 — Testing and Evaluation

- [ ] Backend unit tests.
- [ ] Frontend tests.
- [ ] API integration tests.
- [ ] Image processing tests.
- [ ] CBIR accuracy evaluation.
- [ ] Precision@K and Recall@K evaluation.
- [ ] mAP calculation.
- [ ] Search performance evaluation.
- [ ] Docker deployment testing.

---

## 🔮 Future Improvements

Potential extensions include:

- Compare DINOv2 ViT-S/14 with ViT-B/14 or SigLIP embeddings.
- HNSW approximate nearest-neighbor indexing in `pgvector` for million-scale catalogs.
- GPU acceleration where supported.
- Advanced similarity ranking.
- Search filtering by category and price.
- Search history.
- Personalized product recommendations.
- Image-based recommendations.
- Retrieval performance optimization.
- Model fine-tuning on an e-commerce product dataset.

---

## 📊 Project Scope

The project combines three main areas:

**1. Web Development**

Building a full-stack e-commerce platform using React, TypeScript, Django and PostgreSQL.

**2. Computer Vision and Deep Learning**

Using Pillow, OpenCV, and a pretrained DINOv2 ViT-S/14 (`facebook/dinov2-small`) Vision Transformer to extract 384-D visual embeddings from product images.

**3. Information Retrieval**

Comparing extracted feature vectors to identify, retrieve and rank visually similar products.

The objective is to demonstrate how deep learning and image retrieval techniques can improve product discovery in modern e-commerce applications.

---

## 👨‍💻 Development

This project is developed as an academic and practical software engineering project.

| Component | Technology |
|---|---|
| Project | CBIR E-Commerce Platform |
| Frontend | React + TypeScript |
| Backend | Django + Django REST Framework |
| Database | PostgreSQL + `pgvector` |
| Deep Learning | PyTorch + Hugging Face Transformers |
| Feature Extraction | DINOv2 ViT-S/14 (`facebook/dinov2-small`, 384-D CLS) |
| Image Processing | Pillow + OpenCV |
| Numerical Computation | NumPy |
| Similarity Search | `pgvector` CosineDistance + NumPy fallback |
| Containerization | Docker + Docker Compose |

---

## 📄 License

This project is developed for educational and academic purposes.

A formal open-source license can be added when the project distribution terms are decided.