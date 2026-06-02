from flask import Flask, render_template, request, redirect, url_for, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask import Response
from datetime import datetime
import os
from minio import Minio
from parsers.factory import ParserFactory
from detector import PlatformDetector
from fetcher import PageFetcher
#from universal_scraper import UniversalScraper
from mapper import ProductMapper
from product_data import ProductData
from ai_generator import AIGenerator
from flask_login import UserMixin
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
import bcrypt
from celery import Celery


app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL')
app.config['REDIS_URL'] = os.getenv('REDIS_URL', 'redis://redis:6379/0')
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev-key-change-in-production')  # добавить
db = SQLAlchemy(app)

# Celery Setup
celery = Celery(app.name, broker=app.config['REDIS_URL'])
celery.conf.update(result_backend=app.config['REDIS_URL'])


# Flask-Login setup
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

@login_manager.user_loader
def load_user(user_id):
    return Customer.query.get(int(user_id))


class Customer(UserMixin, db.Model):
    __tablename__ = 'customers'
    user_id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100))  # ← добавить
    email = db.Column(db.String(255), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    subscription_status = db.Column(db.String(20), default='free')
    stripe_customer_id = db.Column(db.String(255))
    subscription_end = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    @property
    def password(self):
        raise AttributeError('password is not a readable attribute')
    
    @password.setter
    def password(self, password):
        self.password_hash = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
    
    def verify_password(self, password):
        return bcrypt.checkpw(password.encode('utf-8'), self.password_hash.encode('utf-8'))
    
    def get_id(self):
        return str(self.user_id)

class GenerationBatch(db.Model):
    __tablename__ = 'generation_batches'
    batch_id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('customers.user_id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    total_links = db.Column(db.Integer, nullable=False)
    processed_links = db.Column(db.Integer, default=0)
    status = db.Column(db.String(20), default='processing')
    keywords = db.Column(db.Text)  



class BronzeFile(db.Model):
    __tablename__ = 'bronze_files'
    file_id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('customers.user_id'))
    batch_id = db.Column(db.Integer, db.ForeignKey('generation_batches.batch_id'))
    source_url = db.Column(db.Text, nullable=False)
    keywords = db.Column(db.Text) 
    bronze_path = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(20), default='pending')
    error_message = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class UserSettings(db.Model):
    __tablename__ = 'user_settings'
    user_id = db.Column(db.Integer, db.ForeignKey('customers.user_id'), primary_key=True)
    language = db.Column(db.String(10), default='et')
    markup_percent = db.Column(db.Integer, default=0)
    default_categories = db.Column(db.String(500))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class AIFieldConfig(db.Model):
    __tablename__ = 'ai_field_configs'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('customers.user_id'), nullable=False)
    column_name = db.Column(db.String(200), nullable=False)
    prompt = db.Column(db.Text, nullable=True)
    is_basic = db.Column(db.Boolean, default=False)
    order = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    __table_args__ = (
        db.UniqueConstraint('user_id', 'column_name', name='unique_column_per_user'),
    )

class Product(db.Model):
    __tablename__ = 'products'
    # Primary key  
    product_id = db.Column(db.Integer, primary_key=True)
    # Foreign keys
    batch_id = db.Column(db.Integer, db.ForeignKey('generation_batches.batch_id'))
    user_id = db.Column(db.Integer, db.ForeignKey('customers.user_id'))
    bronze_file_id = db.Column(db.Integer, db.ForeignKey('bronze_files.file_id'))
    # Source
    source_url = db.Column(db.Text)
    name = db.Column(db.String(500))
    # AI Generated fields (main content)    
    ai_name = db.Column(db.String(500))
    ai_description = db.Column(db.Text)
    ai_short_description = db.Column(db.Text)
    ai_meta_title = db.Column(db.String(200))
    ai_meta_description = db.Column(db.String(500))
    ai_categories = db.Column(db.String(500))
    ai_tags = db.Column(db.String(500))
    # SEO keywords
    keywords = db.Column(db.Text)
    # WooCommerce standard fields
    id = db.Column(db.Integer)
    Type = db.Column(db.String(20), default='simple')
    SKU = db.Column(db.String(100))
    Published = db.Column(db.Integer, default=0)
    Is_featured = db.Column(db.Integer, default=0)
    Visibility_in_catalog = db.Column(db.String(20), default='visible')
    Short_description = db.Column(db.Text)
    Description = db.Column(db.Text)
    Date_sale_price_starts = db.Column(db.DateTime)
    Date_sale_price_ends = db.Column(db.DateTime)
    Tax_status = db.Column(db.String(20), default='taxable')
    Tax_class = db.Column(db.String(50))
    In_stock = db.Column(db.Integer, default=1)
    Stock = db.Column(db.Integer)
    Low_stock_amount = db.Column(db.Integer)
    Backorders_allowed = db.Column(db.String(20), default='no')
    Sold_individually = db.Column(db.Integer, default=0)
    Weight_kg = db.Column(db.Numeric(10,2))
    Length_cm = db.Column(db.Numeric(10,2))
    Width_cm = db.Column(db.Numeric(10,2))
    Height_cm = db.Column(db.Numeric(10,2))
    Allow_customer_reviews = db.Column(db.Integer, default=1)
    Purchase_note = db.Column(db.Text)
    Sale_price = db.Column(db.Numeric(10,2))
    Regular_price = db.Column(db.Numeric(10,2))
    Categories = db.Column(db.String(500))
    Tags = db.Column(db.String(500))
    Shipping_class = db.Column(db.String(100))
    Images = db.Column(db.Text)
    Download_limit = db.Column(db.Integer)
    Download_expiry_days = db.Column(db.Integer)
    Parent = db.Column(db.String(100))
    Grouped_products = db.Column(db.Text)
    Upsells = db.Column(db.Text)
    Cross_sells = db.Column(db.Text)
    External_URL = db.Column(db.Text)
    Button_text = db.Column(db.String(255))
    Position = db.Column(db.Integer)
    # System fields (not exported)
    error_message = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    custom_fields = db.Column(db.JSON, default=dict)  # {"_yoast_wpseo_title": "value", ...}

class ProductSaver:
    @staticmethod
    def save(product_data, batch_id, bronze_id, user_id=1):
        """Save any product data to database"""
        try:
            # Map data to Product fields
            product_fields = ProductMapper.map_to_product(
                product_data, batch_id, bronze_id, user_id
            )
            
            # Add AI fields if present in product_data
            ai_fields = {
                'ai_name': product_data.get('ai_name'),
                'ai_description': product_data.get('ai_description'),
                'ai_short_description': product_data.get('ai_short_description'),
                'ai_categories': product_data.get('ai_categories'),
                'ai_tags': product_data.get('ai_tags'),
                'ai_meta_title': product_data.get('ai_meta_title'),
                'ai_meta_description': product_data.get('ai_meta_description'),
            }
            
            # Merge AI fields (only if they exist in the model)
            product_fields.update({k: v for k, v in ai_fields.items() if v is not None})
            
            # Extract custom fields (fields not in Product model)
            known_fields = [column.name for column in Product.__table__.columns]
            custom_fields = {}
            
            for key, value in product_data.items():
                # Skip keys that are already in Product model or are internal
                if key not in known_fields and key not in ['batch_id', 'bronze_id', 'user_id']:
                    # Also skip the AI fields (they're already handled above)
                    if not key.startswith('ai_'):
                        custom_fields[key] = value
            
            # Add custom_fields to product_fields
            product_fields['custom_fields'] = custom_fields
            
            # Create Product instance
            product = Product(**product_fields)
            
            db.session.add(product)
            db.session.commit()
            print(f"Saved product: {product.name}")
            if product.ai_description:
                print(f"AI description generated: {product.ai_description[:100]}...")
            if custom_fields:
                print(f"Custom fields saved: {list(custom_fields.keys())}")
            return product.product_id
            
        except Exception as e:
            print(f"Error saving product: {e}")
            db.session.rollback()
            return None
        


@celery.task
def process_link(bronze_id, url, keywords='', user_id=None):
    from app import app, db, BronzeFile, ProductSaver, AIFieldConfig, UserSettings
    from minio import Minio
    from parsers.factory import ParserFactory
    from detector import PlatformDetector
    from fetcher import PageFetcher
    from product_data import ProductData
    from mapper import ProductMapper
    from ai_generator import AIGenerator
    import os
    import io
    
    with app.app_context():
        print(f'Processing: {url}')
        print(f"DEBUG: user_id в Celery = {user_id}")
        try:
            # 1. Fetch HTML with fallback
            fetcher = PageFetcher()
            html, method = fetcher.fetch(url)
            
            if not html:
                raise Exception("Failed to fetch HTML with all methods")
            
            print(f"Fetched with: {method}")
            
            # 2. Get bronze record
            bronze = BronzeFile.query.get(bronze_id)
            if not bronze:
                raise Exception(f"Bronze file {bronze_id} not found")
            
            # 3. Save HTML to MinIO (BRONZE)
            minio_client = Minio(
                os.getenv('MINIO_ENDPOINT', 'minio:9000'),
                access_key=os.getenv('MINIO_ACCESS_KEY'),
                secret_key=os.getenv('MINIO_SECRET_KEY'),
                secure=False
            )
            
            if not minio_client.bucket_exists('bronze'):
                minio_client.make_bucket('bronze')
            
            data_bytes = html.encode('utf-8')
            data_stream = io.BytesIO(data_bytes)
            
            minio_client.put_object(
                'bronze',
                bronze.bronze_path,
                data=data_stream,
                length=len(data_bytes),
                content_type='text/html'
            )
            
            # 4. Detect platform with Wappalyzer
            detector = PlatformDetector()
            technologies = detector.detect(html, url)
            print(f"Detected: {technologies}")
            
            # 5. Parse with standard parser
            parser = ParserFactory.create_parser_from_detection(html, url, technologies)
            raw_data = parser.extract()
            
            # Check if extraction was successful
            if not raw_data.get('title'):
                raise Exception("No title found")
            
            # 6. Create intermediate ProductData object
            product = ProductData(
                raw=raw_data,
                name=raw_data.get('title'),
                sku=raw_data.get('sku'),
                regular_price=raw_data.get('price'),
                description=raw_data.get('description'),
                short_description=raw_data.get('short_description'),
                images=raw_data.get('images', []),
                categories=raw_data.get('categories', []),
                tags=raw_data.get('tags', []),
                source_url=url,
                bronze_path=bronze.bronze_path,
                product_type='simple',
                published=False,
                in_stock=True,
                tax_status='taxable',
                visibility='visible',
                allow_reviews=True,
                backorders_allowed='no',
                status='parsed'
            )
            
            # 7. Convert to dict for saving
            product_dict = product.to_dict()
            product_dict['name'] = product.name
            print(f"DEBUG raw_data: {raw_data}")
            
            # 8. Get user's field configurations (for custom prompts)
            user_fields = AIFieldConfig.query.filter_by(user_id=user_id).order_by(AIFieldConfig.order).all()
            
            # 9. Get user settings (language only)
            user_settings = UserSettings.query.get(user_id)
            language = user_settings.language if user_settings else 'en'
            
            # 10. AI GENERATION for ALL fields
            ai_result = {}
            try:
                # Prepare prompts for all fields
                custom_prompts = {}
                all_fields = []
                for field in user_fields:
                    all_fields.append(field.column_name)
                    custom_prompts[field.column_name] = field.prompt or f'Generate {field.column_name} for this product'
                
                ai_gen = AIGenerator()
                ai_result = ai_gen.generate_product_content({
                    'name': product.name,
                    'sku': product.sku,
                    'regular_price': product.regular_price,
                    'description': product.description,
                    'language': language,
                    'keywords': keywords,
                    'all_fields': all_fields,
                    'custom_prompts': custom_prompts
                })
                
                print(f"AI content generated for {len(ai_result)} fields")
                
            except Exception as ai_e:
                print(f"AI generation failed: {ai_e}")
                # Fallback: try without custom fields (just basic fields)
                try:
                    basic_fields = ['Name', 'Description', 'Short description', 'Categories', 'Tags']
                    basic_prompts = {
                        'Name': 'Generate product name',
                        'Description': 'Generate detailed description',
                        'Short description': 'Generate short description',
                        'Categories': 'Suggest categories',
                        'Tags': 'Suggest tags'
                    }
                    
                    ai_gen = AIGenerator()
                    fallback_result = ai_gen.generate_product_content({
                        'name': product.name,
                        'sku': product.sku,
                        'regular_price': product.regular_price,
                        'description': product.description,
                        'language': language,
                        'keywords': keywords,
                        'all_fields': basic_fields,
                        'custom_prompts': basic_prompts
                    })
                    
                    # Merge fallback result
                    for field_name, value in fallback_result.items():
                        product_dict[field_name] = value
                    
                    print(f"Fallback AI generated {len(fallback_result)} basic fields")
                    
                except Exception as fallback_e:
                    print(f"Fallback AI also failed: {fallback_e}")
            
            # Merge AI results (if any) into product_dict
            for field_name, value in ai_result.items():
                product_dict[field_name] = value
            
            # 11. Save to products table (ProductSaver handles custom fields)
            ProductSaver.save(
                product_data=product_dict,
                batch_id=bronze.batch_id,
                bronze_id=bronze_id,
                user_id=user_id
            )
            
            # 12. Update batch progress
            print(f"DEBUG: bronze.batch_id = {bronze.batch_id}") 
            batch = GenerationBatch.query.get(bronze.batch_id)
            if batch:
                print(f"DEBUG: batch found, current={batch.processed_links}") 
                batch.processed_links += 1
                db.session.commit()
                print(f"✅ Batch {batch.batch_id} progress: {batch.processed_links}/{batch.total_links}")
                if batch.processed_links >= batch.total_links:
                    batch.status = 'completed'
                    db.session.commit()
                    print(f"✅ Batch {batch.batch_id} marked as completed")            
            else:
                print(f"DEBUG: Batch NOT found for id {bronze.batch_id}") 

            # 13. Update bronze status
            bronze.status = 'completed'
            db.session.commit()
            
            print(f"Parsed and saved: {product.name}")
            return f"Done: {product.name}"
            
        except Exception as e:
            print(f"Error: {e}")
            import traceback
            traceback.print_exc()
            bronze = BronzeFile.query.get(bronze_id)
            if bronze:
                bronze.status = 'failed'
                bronze.error_message = str(e)
                db.session.commit()
            return f"Failed: {e}"


@app.route('/')
def home():
    return render_template('landing.html')

@app.route('/form')
def form():
    return render_template('index.html')

@app.route('/process', methods=['POST'])
def process():
    urls = request.form.getlist('urls')
    keywords_list = request.form.getlist('keywords')
    
    # Фильтруем пустые ссылки
    products = []
    for i, url in enumerate(urls):
        url = url.strip()
        if url:
            keywords = keywords_list[i].strip() if i < len(keywords_list) else ''
            products.append({'url': url, 'keywords': keywords})
    
    if not products:
        return redirect(url_for('form'))
    
    # Create batch
    batch = GenerationBatch(
        user_id=current_user.user_id,
        total_links=len(products)
    )
    db.session.add(batch)
    db.session.flush()
    
    # Create bronze files and start tasks
    for item in products:
        import re
        safe_url = re.sub(r'[^a-zA-Z0-9]', '_', item['url'])[:100]
        
        bronze = BronzeFile(
            user_id=current_user.user_id,
            batch_id=batch.batch_id,
            source_url=item['url'],
            bronze_path=f"bronze/{batch.batch_id}/{safe_url}.html"
        )
        db.session.add(bronze)
        db.session.flush()
        
        process_link.delay(bronze.file_id, item['url'], item['keywords'], current_user.user_id)

    db.session.commit()
    
    return redirect(url_for('status_page', batch_id=batch.batch_id))

@app.route('/test-db')
def test_db():
    try:
        db.create_all()
        return 'Database connected!'
    except Exception as e:
        return str(e)


@app.route('/status/<int:batch_id>')
def status_page(batch_id):
    return render_template('status.html', batch_id=batch_id)

@app.route('/api/batch/<int:batch_id>/status')
def api_batch_status(batch_id):
    batch = GenerationBatch.query.get(batch_id)
    if not batch:
        return jsonify({'error': 'Not found'}), 404
    return jsonify({
        'batch_id': batch.batch_id,
        'total': batch.total_links,
        'processed': batch.processed_links,
        'status': batch.status
    })

@app.route('/api/batch/<int:batch_id>/products')
def api_batch_products(batch_id):
    products = Product.query.filter_by(batch_id=batch_id).all()
    
    if not products:
        return jsonify([])
    
    # Get user's field configurations for dynamic columns
    user_id = products[0].user_id
    field_configs = AIFieldConfig.query.filter_by(user_id=user_id).order_by(AIFieldConfig.order).all()
    
    result = []
    for p in products:
        product_data = {
            'product_id': p.product_id,
            'custom_fields': p.custom_fields or {}
        }
        
        # Add all fields from field_configs (user's custom order)
        for fc in field_configs:
            col_name = fc.column_name
            value = None
            
            # Check AI fields first
            if col_name == 'ai_name':
                value = p.ai_name
            elif col_name == 'ai_description':
                value = p.ai_description
            elif col_name == 'ai_short_description':
                value = p.ai_short_description
            elif col_name == 'ai_meta_title':
                value = p.ai_meta_title
            elif col_name == 'ai_meta_description':
                value = p.ai_meta_description
            elif col_name == 'ai_categories':
                value = p.ai_categories
            elif col_name == 'ai_tags':
                value = p.ai_tags
            # Check if it's a direct Product model field
            elif hasattr(p, col_name):
                raw_value = getattr(p, col_name)
                # Handle dates and decimals
                if hasattr(raw_value, 'isoformat'):
                    value = raw_value.isoformat()
                elif hasattr(raw_value, '__float__') and raw_value is not None:
                    value = float(raw_value)
                else:
                    value = raw_value
            # Check custom fields (from JSON)
            elif p.custom_fields and col_name in p.custom_fields:
                value = p.custom_fields[col_name]
            else:
                value = None
            
            # Special handling for specific WooCommerce fields
            if col_name == 'In stock?':
                value = 'instock' if p.In_stock == 1 else 'outofstock'
            elif col_name == 'Name':
                value = p.ai_name or p.name or ''
            elif col_name == 'Short description':
                value = p.ai_short_description or p.Short_description or ''
            elif col_name == 'Description':
                value = p.ai_description or p.Description or ''
            elif col_name == 'Categories':
                value = p.ai_categories or p.Categories or ''
            elif col_name == 'Tags':
                value = p.ai_tags or p.Tags or ''
            
            product_data[col_name] = value
        
        result.append(product_data)
    
    return jsonify(result)

@app.route('/api/product/<int:product_id>', methods=['PUT'])
def api_update_product(product_id):
    product = Product.query.get(product_id)
    if not product:
        return jsonify({'error': 'Not found'}), 404    
    data = request.json   
    # AI fields
    if 'ai_name' in data:
        product.ai_name = data['ai_name']
    if 'ai_description' in data:
        product.ai_description = data['ai_description']
    if 'ai_short_description' in data:
        product.ai_short_description = data['ai_short_description']
    if 'ai_meta_title' in data:
        product.ai_meta_title = data['ai_meta_title']
    if 'ai_meta_description' in data:
        product.ai_meta_description = data['ai_meta_description']
    if 'ai_categories' in data:
        product.ai_categories = data['ai_categories']
    if 'ai_tags' in data:
        product.ai_tags = data['ai_tags']
    if 'keywords' in data:
        product.keywords = data['keywords']    
    # WooCommerce fields
    if 'SKU' in data:
        product.SKU = data['SKU']
    if 'Type' in data:
        product.Type = data['Type']
    if 'Regular_price' in data:
        product.Regular_price = data['Regular_price']
    if 'Sale_price' in data:
        product.Sale_price = data['Sale_price']
    if 'Stock' in data:
        product.Stock = data['Stock']
    if 'Low_stock_amount' in data:
        product.Low_stock_amount = data['Low_stock_amount']
    if 'Backorders_allowed' in data:
        product.Backorders_allowed = data['Backorders_allowed']
    if 'Sold_individually' in data:
        product.Sold_individually = data['Sold_individually']
    if 'Published' in data:
        product.Published = data['Published']
    if 'Is_featured' in data:
        product.Is_featured = data['Is_featured']
    if 'Visibility_in_catalog' in data:
        product.Visibility_in_catalog = data['Visibility_in_catalog']
    if 'Weight_kg' in data:
        product.Weight_kg = data['Weight_kg']
    if 'Length_cm' in data:
        product.Length_cm = data['Length_cm']
    if 'Width_cm' in data:
        product.Width_cm = data['Width_cm']
    if 'Height_cm' in data:
        product.Height_cm = data['Height_cm']
    if 'Shipping_class' in data:
        product.Shipping_class = data['Shipping_class']
    if 'Tax_status' in data:
        product.Tax_status = data['Tax_status']
    if 'Tax_class' in data:
        product.Tax_class = data['Tax_class']
    if 'In_stock' in data:
        product.In_stock = data['In_stock']
    if 'Categories' in data:
        product.Categories = data['Categories']
    if 'Tags' in data:
        product.Tags = data['Tags']
    if 'Images' in data:
        product.Images = data['Images']
    if 'Purchase_note' in data:
        product.Purchase_note = data['Purchase_note']
    if 'Position' in data:
        product.Position = data['Position']
    if 'Date_sale_price_starts' in data:
        product.Date_sale_price_starts = data['Date_sale_price_starts']
    if 'Date_sale_price_ends' in data:
        product.Date_sale_price_ends = data['Date_sale_price_ends']
    if 'Allow_customer_reviews' in data:
        product.Allow_customer_reviews = data['Allow_customer_reviews']
    if 'Upsells' in data:
        product.Upsells = data['Upsells']
    if 'Cross_sells' in data:
        product.Cross_sells = data['Cross_sells']
    if 'Parent' in data:
        product.Parent = data['Parent']
    if 'Download_limit' in data:
        product.Download_limit = data['Download_limit']
    if 'Download_expiry_days' in data:
        product.Download_expiry_days = data['Download_expiry_days']
    if 'External_URL' in data:
        product.External_URL = data['External_URL']
    if 'Button_text' in data:
        product.Button_text = data['Button_text']
    if 'Grouped_products' in data:
        product.Grouped_products = data['Grouped_products']

    product.updated_at = datetime.utcnow()
    db.session.commit()
    return jsonify({'success': True})

@app.route('/api/batch/<int:batch_id>/export')
def api_export_csv(batch_id):
    products = Product.query.filter_by(batch_id=batch_id).all()
    
    if not products:
        return jsonify({'error': 'No products found'}), 404
    
    # Get user's field configurations for order and column names
    user_id = products[0].user_id
    field_configs = AIFieldConfig.query.filter_by(user_id=user_id).order_by(AIFieldConfig.order).all()
    
    import io
    import csv
    from datetime import datetime
    
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Headers from field_configs (user's custom order)
    headers = [fc.column_name for fc in field_configs]
    writer.writerow(headers)
    
    for p in products:
        row = []
        for fc in field_configs:
            col_name = fc.column_name
            value = ''
            
            # Check AI fields first
            if col_name == 'ai_name':
                value = p.ai_name or ''
            elif col_name == 'ai_description':
                value = p.ai_description or ''
            elif col_name == 'ai_short_description':
                value = p.ai_short_description or ''
            elif col_name == 'ai_meta_title':
                value = p.ai_meta_title or ''
            elif col_name == 'ai_meta_description':
                value = p.ai_meta_description or ''
            elif col_name == 'ai_categories':
                value = p.ai_categories or ''
            elif col_name == 'ai_tags':
                value = p.ai_tags or ''
            # Check if it's a direct Product model field
            elif hasattr(p, col_name):
                raw_value = getattr(p, col_name)
                # Format dates
                if hasattr(raw_value, 'strftime'):
                    value = raw_value.strftime('%Y-%m-%d')
                elif raw_value is not None:
                    value = raw_value
                else:
                    value = ''
            # Check custom fields (from JSON)
            elif p.custom_fields and col_name in p.custom_fields:
                value = p.custom_fields.get(col_name, '')
            else:
                value = ''
            
            # Special handling for specific WooCommerce fields
            if col_name == 'In stock?':
                value = 'instock' if p.In_stock == 1 else 'outofstock'
            elif col_name == 'Name':
                value = p.ai_name or p.name or ''
            elif col_name == 'Short description':
                value = p.ai_short_description or p.Short_description or ''
            elif col_name == 'Description':
                value = p.ai_description or p.Description or ''
            elif col_name == 'Categories':
                value = p.ai_categories or p.Categories or ''
            elif col_name == 'Tags':
                value = p.ai_tags or p.Tags or ''
            
            # Convert to string for CSV
            if value is None:
                value = ''
            elif isinstance(value, (int, float)) and col_name not in ['ID', 'Published', 'Is featured?']:
                value = str(value)
            elif not isinstance(value, str):
                value = str(value)
            
            row.append(value)
        
        writer.writerow(row)
    
    response = Response(output.getvalue(), mimetype='text/csv')
    response.headers['Content-Disposition'] = f'attachment; filename=woocommerce_batch_{batch_id}.csv'
    return response

@app.route('/settings')
def settings_page():
    return render_template('user_settings.html')

@app.route('/api/settings', methods=['GET'])
def api_get_settings():
    user_id = 1
    settings = UserSettings.query.get(user_id)
    if not settings:
        return jsonify({
            'language': 'et',
            'markup_percent': 0,
            'default_categories': ''
        })
    return jsonify({
        'language': settings.language,
        'markup_percent': settings.markup_percent,
        'default_categories': settings.default_categories or ''
    })

@app.route('/api/settings', methods=['POST'])
def api_save_settings():
    user_id = 1
    data = request.json
    
    settings = UserSettings.query.get(user_id)
    if not settings:
        settings = UserSettings(user_id=user_id)
        db.session.add(settings)
    
    settings.language = data.get('language', 'et')
    settings.markup_percent = data.get('markup_percent', 0)
    settings.default_categories = data.get('default_categories', '')
    
    db.session.commit()
    return jsonify({'success': True, 'message': 'Settings saved!'})

@app.route('/api/fields', methods=['GET'])
@login_required
def api_get_fields():
    """Get all AI field configurations for current user"""
    fields = AIFieldConfig.query.filter_by(user_id=current_user.user_id).order_by(AIFieldConfig.order).all()
    
    return jsonify([{
        'id': f.id,
        'column_name': f.column_name,
        'prompt': f.prompt,
        'is_basic': f.is_basic,
        'order': f.order
    } for f in fields])


@app.route('/api/fields', methods=['POST'])
@login_required
def api_create_field():
    """Create a new custom field"""
    data = request.json
    column_name = data.get('column_name', '').strip()
    prompt = data.get('prompt', '')
    
    if not column_name:
        return jsonify({'error': 'Column name is required'}), 400
    
    # Check if column_name already exists for this user
    existing = AIFieldConfig.query.filter_by(user_id=current_user.user_id, column_name=column_name).first()
    if existing:
        return jsonify({'error': f'Column "{column_name}" already exists'}), 400
    
    # Find max order
    max_order = db.session.query(db.func.max(AIFieldConfig.order)).filter_by(user_id=current_user.user_id).scalar() or 0
    
    new_field = AIFieldConfig(
        user_id=current_user.user_id,
        column_name=column_name,
        prompt=prompt,
        is_basic=False,
        order=max_order + 1
    )
    db.session.add(new_field)
    db.session.commit()
    
    return jsonify({
        'success': True,
        'field': {
            'id': new_field.id,
            'column_name': new_field.column_name,
            'prompt': new_field.prompt,
            'is_basic': new_field.is_basic,
            'order': new_field.order
        }
    })


@app.route('/api/fields/<int:field_id>', methods=['PUT'])
@login_required
def api_update_field(field_id):
    """Update field (column_name for custom, prompt for all)"""
    field = AIFieldConfig.query.get_or_404(field_id)
    
    if field.user_id != current_user.user_id:
        return jsonify({'error': 'Unauthorized'}), 403
    
    data = request.json
    
    # Update column_name (only for custom fields)
    if 'column_name' in data and not field.is_basic:
        new_name = data['column_name'].strip()
        if new_name:
            # Check uniqueness
            existing = AIFieldConfig.query.filter_by(user_id=current_user.user_id, column_name=new_name).first()
            if existing and existing.id != field_id:
                return jsonify({'error': f'Column "{new_name}" already exists'}), 400
            field.column_name = new_name
    
    # Update prompt (for all fields)
    if 'prompt' in data:
        field.prompt = data['prompt']
    
    db.session.commit()
    return jsonify({'success': True})


@app.route('/api/fields/<int:field_id>', methods=['DELETE'])
@login_required
def api_delete_field(field_id):
    """Delete custom field (basic fields cannot be deleted)"""
    field = AIFieldConfig.query.get_or_404(field_id)
    
    if field.user_id != current_user.user_id:
        return jsonify({'error': 'Unauthorized'}), 403
    
    if field.is_basic:
        return jsonify({'error': 'Cannot delete basic field'}), 400
    
    db.session.delete(field)
    db.session.commit()
    
    return jsonify({'success': True})


@app.route('/api/fields/reorder', methods=['POST'])
@login_required
def api_reorder_fields():
    """Reorder fields (send array of field IDs in new order)"""
    data = request.json
    field_ids = data.get('order', [])
    
    for idx, field_id in enumerate(field_ids):
        field = AIFieldConfig.query.get(field_id)
        if field and field.user_id == current_user.user_id:
            field.order = idx + 1
    
    db.session.commit()
    return jsonify({'success': True})

@app.route('/field-settings')
@login_required
def field_settings():
    return render_template('field_settings.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        password = request.form.get('password')
        
        # Check if user exists
        if Customer.query.filter_by(email=email).first():
            return render_template('register.html', error='Email already registered')
        
        # Create user
        user = Customer(name=name, email=email)
        user.password = password
        db.session.add(user)
        db.session.commit()
        
        # Create default settings for user
        settings = UserSettings(user_id=user.user_id)
        db.session.add(settings)
        
        # Create default AI fields for user (ALL Product fields)
        basic_fields = [
            # AI generated fields
            {'column_name': 'ai_name', 'prompt': 'Generate a compelling product name based on the original product', 'order': 1},
            {'column_name': 'ai_description', 'prompt': 'Generate a detailed, SEO-optimized product description (min 150 words)', 'order': 2},
            {'column_name': 'ai_short_description', 'prompt': 'Generate a short, punchy description for product cards (max 100 chars)', 'order': 3},
            {'column_name': 'ai_meta_title', 'prompt': 'Generate an SEO meta title with primary keyword (max 60 chars)', 'order': 4},
            {'column_name': 'ai_meta_description', 'prompt': 'Generate an SEO meta description (max 160 chars)', 'order': 5},
            {'column_name': 'ai_categories', 'prompt': 'Suggest relevant product categories (comma separated, use > for hierarchy)', 'order': 6},
            {'column_name': 'ai_tags', 'prompt': 'Suggest relevant tags/keywords (comma separated)', 'order': 7},
            
            # WooCommerce standard fields
            {'column_name': 'ID', 'prompt': 'Leave empty for new products', 'order': 8},
            {'column_name': 'Type', 'prompt': 'Product type: simple, variable, external, or grouped', 'order': 9},
            {'column_name': 'SKU', 'prompt': 'Generate a unique SKU based on product name and brand', 'order': 10},
            {'column_name': 'Name', 'prompt': 'Product name (original from source)', 'order': 11},
            {'column_name': 'Published', 'prompt': '1 for published, 0 for draft, -1 for private', 'order': 12},
            {'column_name': 'Is featured?', 'prompt': '1 to feature this product, 0 otherwise', 'order': 13},
            {'column_name': 'Visibility in catalog', 'prompt': 'visible, catalog, search, or hidden', 'order': 14},
            {'column_name': 'Short description', 'prompt': 'Short description for product cards (original or AI)', 'order': 15},
            {'column_name': 'Description', 'prompt': 'Full product description (original or AI)', 'order': 16},
            {'column_name': 'Date sale price starts', 'prompt': 'Sale start date (YYYY-MM-DD format)', 'order': 17},
            {'column_name': 'Date sale price ends', 'prompt': 'Sale end date (YYYY-MM-DD format)', 'order': 18},
            {'column_name': 'Tax status', 'prompt': 'taxable, shipping, or none', 'order': 19},
            {'column_name': 'Tax class', 'prompt': 'standard, reduced-rate, zero-rate, or custom', 'order': 20},
            {'column_name': 'In stock?', 'prompt': '1 for in stock, 0 for out of stock', 'order': 21},
            {'column_name': 'Stock', 'prompt': 'Quantity in stock', 'order': 22},
            {'column_name': 'Low stock amount', 'prompt': 'Threshold for low stock notification', 'order': 23},
            {'column_name': 'Backorders allowed?', 'prompt': 'no, yes, or notify', 'order': 24},
            {'column_name': 'Sold individually?', 'prompt': '1 to allow only one per order, 0 for unlimited', 'order': 25},
            {'column_name': 'Weight (kg)', 'prompt': 'Product weight in kilograms', 'order': 26},
            {'column_name': 'Length (cm)', 'prompt': 'Product length in centimeters', 'order': 27},
            {'column_name': 'Width (cm)', 'prompt': 'Product width in centimeters', 'order': 28},
            {'column_name': 'Height (cm)', 'prompt': 'Product height in centimeters', 'order': 29},
            {'column_name': 'Allow customer reviews?', 'prompt': '1 to allow reviews, 0 to disable', 'order': 30},
            {'column_name': 'Purchase note', 'prompt': 'Note shown when product is added to cart', 'order': 31},
            {'column_name': 'Sale price', 'prompt': 'Discounted price (if any)', 'order': 32},
            {'column_name': 'Regular price', 'prompt': 'Original price from source + markup', 'order': 33},
            {'column_name': 'Categories', 'prompt': 'Product categories (comma separated)', 'order': 34},
            {'column_name': 'Tags', 'prompt': 'Product tags (comma separated)', 'order': 35},
            {'column_name': 'Shipping class', 'prompt': 'Shipping class name (e.g., heavy, fragile)', 'order': 36},
            {'column_name': 'Images', 'prompt': 'Image URLs from source (comma separated, first is main)', 'order': 37},
            {'column_name': 'Download limit', 'prompt': 'Number of times digital product can be downloaded', 'order': 38},
            {'column_name': 'Download expiry days', 'prompt': 'Days until download link expires', 'order': 39},
            {'column_name': 'Parent', 'prompt': 'Parent product SKU (for variations)', 'order': 40},
            {'column_name': 'Grouped products', 'prompt': 'SKUs of grouped products (comma separated)', 'order': 41},
            {'column_name': 'Upsells', 'prompt': 'Upsell product SKUs (comma separated)', 'order': 42},
            {'column_name': 'Cross-sells', 'prompt': 'Cross-sell product SKUs (comma separated)', 'order': 43},
            {'column_name': 'External URL', 'prompt': 'URL for external/affiliate products', 'order': 44},
            {'column_name': 'Button text', 'prompt': 'Button text for external products', 'order': 45},
            {'column_name': 'Position', 'prompt': 'Product sorting position', 'order': 46},
        ]
        
        for field in basic_fields:
            existing = AIFieldConfig.query.filter_by(user_id=user.user_id, column_name=field['column_name']).first()
            if not existing:
                new_field = AIFieldConfig(
                    user_id=user.user_id,
                    column_name=field['column_name'],
                    prompt=field['prompt'],
                    is_basic=True,
                    order=field['order']
                )
                db.session.add(new_field)
        
        db.session.commit()
        login_user(user)
        
        # Redirect to settings page
        return redirect(url_for('settings_page'))
    
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        
        user = Customer.query.filter_by(email=email).first()
        if user and user.verify_password(password):
            login_user(user)
            return redirect(url_for('form'))
        
        return render_template('login.html', error='Invalid email or password')
    
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)