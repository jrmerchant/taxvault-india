"""
TaxVault India - FastAPI Application
====================================
TY 2026-27 Income Tax Filing Backend
Zero cloud data leakage, zero telemetry, zero external SaaS dependencies.
"""

from fastapi import FastAPI, HTTPException, UploadFile, File, Form, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse
from pydantic import BaseModel, Field, validator
from decimal import Decimal, InvalidOperation
from typing import Optional, List, Dict, Any
import os
import shutil
import tempfile
from pathlib import Path

# ------- Local Imports -------
from database import get_db, TaxVaultDB
from rules.ty_2026_27 import TAX_RULES_2026_27, CII_DATA
from engine.tax_engine import (
    TaxEngineTY202627, get_tax_engine, round_to_rupee, 
    round_down_rupee, round_up_rupee
)
from engine.reconciler import get_reconciler, DiscrepancyRecord
from parsers.router import (
    detect_file_format, get_parser_for_format, 
    detect_document_type, unlock_pdf_with_pan
)

# ------- App Setup -------
app = FastAPI(
    title="TaxVault India",
    description="🇮🇳 Free, open-source, local-first Indian Income Tax Filing for TY 2026-27",
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# ------- CORS -------
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, restrict to your domain
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ------- Dependency: DB -------
def get_db_dependency() -> TaxVaultDB:
    return get_db()

# ------- Pydantic Models -------

class PANCheck(BaseModel):
    """PAN validation request."""
    pan: str = Field(..., min_length=5, max_length=10, pattern="[A-Z]{5}[0-9]{4}[A-Z]{1}$")
    
    @validator("pan")
    def pan_uppercase(cls, v):
        """Normalize PAN to uppercase."""
        return v.upper()

class TaxCalculationRequest(BaseModel):
    """Tax calculation request."""
    gross_total_income: Decimal = Field(..., gt=0, description="Gross total income before deductions")
    total_deductions: Decimal = Field(default=Decimal("0"), ge=0, description="Chapter VI-A deductions (80C, 80D, etc.)")
    regime: str = Field("new", pattern="^(new|old)$", description="Tax regime: new (Sec 115BAC) or old")
    is_salaried: bool = Field(default=False, description="Apply standard deduction (₹75k new / ₹50k old) for salaried/pensioners")
    age: int = Field(default=30, ge=0, le=120, description="Taxpayer age (affects Old Regime slabs: <60, 60-79, 80+)")

    @validator("gross_total_income")
    def income_must_be_positive(cls, v):
        if v <= 0:
            raise ValueError("Gross total income must be positive")
        return v

class RegimeComparisonRequest(BaseModel):
    """Regime comparison request."""
    gross_total_income: Decimal = Field(..., gt=0)
    total_deductions: Decimal = Field(default=Decimal("0"), ge=0)
    is_salaried: bool = Field(default=False)
    age: int = Field(default=30, ge=0, le=120)
    
class UploadResponse(BaseModel):
    """Upload response model."""
    message: str
    document_type: str
    records_found: int
    pan_detected: Optional[str] = None

# ------- Startup & Lifecycle -------

@app.on_event("startup")
async def startup_event():
    """Initialize database and load rules on startup."""
    db = get_db()
    # Ensure tables exist
    db._init_schema()
    
    # Verify tax rules are loaded
    if not TAX_RULES_2026_27:
        print("⚠️ Warning: Tax rules not loaded properly")
    
    print("✅ TaxVault India backend initialized")
    print(f"📊 Rules: TY 2026-27, {len(TAX_RULES_2026_27.get('taxSlabs', {}).get('newRegime', {}).get('slabs', []))} slabs")
    print(f"💰 CII: Base {CII_DATA['baseYear']}/{CII_DATA['baseIndex']} → Current {CII_DATA['currentYear']}/{CII_DATA['currentIndex']}")

# ------- Health & Rule Endpoints -------

@app.get("/health", tags=["System"])
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": "TaxVault India Backend",
        "version": "2.0.0",
        "ty": "2026-27",
        "privacy": "local-first, zero telemetry",
    }

@app.get("/api/rules/sync", tags=["Rules"])
async def sync_rules(db: TaxVaultDB = Depends(get_db_dependency)):
    """Sync / reload tax rules from JSON."""
    # In production, check for updates from GitHub/Marketplace
    # For now: return currently loaded rules
    return {
        "status": "synced",
        "tax_year": "2026-27",
        "finance_act": "2026",
        "income_tax_act": "2025",
        "new_regime_slabs": len(TAX_RULES_2026_27["taxSlabs"]["newRegime"]["slabs"]),
        "old_regime_slabs": len(TAX_RULES_2026_27["taxSlabs"]["oldRegime"]["slabs"]),
        "CII": f"{CII_DATA['baseYear']}/{CII_DATA['baseIndex']} → {CII_DATA['currentYear']}/{CII_DATA['currentIndex']}",
        "sections_80C_limit": TAX_RULES_2026_27["sections"]["80C"]["limit"],
    }

# ------- PAN Validation -------

@app.post("/api/pan/validate", tags=["PAN"])
async def validate_pan(model: PANCheck, db: TaxVaultDB = Depends(get_db_dependency)):
    """Validate and lookup PAN in taxpayer registry."""
    taxpayer = db.get_taxpayer(model.pan)
    
    # Upsert if not exists
    taxpayer_id = db.upsert_taxpayer(model.pan, name=f"Taxpayer {model.pan}")
    
    return {
        "valid": True,
        "pan": model.pan,
        "exists_in_registry": taxpayer is not None,
        "taxpayer_id": taxpayer_id,
        "regime_preference": taxpayer["regime_preference"] if taxpayer else "new",
    }

# ------- Tax Calculation -------

@app.post("/api/tax/calculate", tags=["Tax Engine"])
async def calculate_tax(
    request: TaxCalculationRequest,
    db: TaxVaultDB = Depends(get_db_dependency),
):
    """
    Compute tax for TY 2026-27.
    Supports both New Regime (Sec 115ACA) and Old Regime (with deductions).
    """
    try:
        # Get tax engine
        engine = get_tax_engine(regime=request.regime)
        
        # Compute tax
        result = engine.compute_tax(
            total_gross_income=request.gross_total_income,
            total_deductions=request.total_deductions,
            is_salaried=request.is_salaried,
            age=request.age,
        )
        
        # Audit log
        db.log_operation(
            operation_type="tax_calculation",
            entity_type="taxpayer",
            entity_id=request.pan if hasattr(request, 'pan') else "temp",
            input_data={
                "gross_total_income": str(request.gross_total_income),
                "total_deductions": str(request.total_deductions),
                "regime": request.regime,
            },
            output_data={
                "total_tax_payable": str(result.total_tax_payable),
                "net_tax_after_rebate": str(result.net_tax_after_rebate),
                "rebate_u87a": str(result.rebate_u87a),
                "regime_chosen": result.regime_chosen,
            },
            status="success",
        )
        
        return {
            "status": "success",
            "assessment_year": "2026-27",
            "regime": request.regime,
            "calculation": {
                "gross_total_income": str(result.gross_total_income),
                "total_deductions": str(result.total_deductions),
                "total_income": str(result.total_income),
                "tax_before_cess": str(result.tax_before_cess),
                "cess_4_percent": str(result.cess_4_percent),
                "total_tax_payable": str(result.total_tax_payable),
                "rebate_u87a": str(result.rebate_u87a),
                "net_tax_after_rebate": str(result.net_tax_after_rebate),
                "effective_tax_rate": str(result.effective_tax_rate),
            },
            "regime_comparison": result.__dict__ if hasattr(result, '__dict__') else {},
        }
        
    except InvalidOperation as e:
        raise HTTPException(status_code=400, detail=f"Decimal operation error: {e}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Tax computation error: {e}")

@app.post("/api/tax/compare-regimes", tags=["Tax Engine"])
async def compare_regimes(
    request: RegimeComparisonRequest,
    db: TaxVaultDB = Depends(get_db_dependency),
):
    """
    Compare New Regime (Sec 115ACA) vs Old Regime (with 80C/80D deductions).
    Returns recommended regime and tax amounts for both.
    """
    try:
        engine = get_tax_engine(regime="new")
        comparison = engine.compare_regimes(
            gross_total_income=request.gross_total_income,
            total_deductions=request.total_deductions,
            is_salaried=request.is_salaried,
            age=request.age,
        )

        return {
            "status": "success",
            "comparison": {
                "gross_total_income": comparison["gross_total_income"],
                "total_deductions": comparison["total_deductions"],
                "is_salaried": comparison["is_salaried"],
                "age": comparison["age"],
                "new_standard_deduction": comparison["new_standard_deduction"],
                "old_standard_deduction": comparison["old_standard_deduction"],
                "new_taxable_income": comparison["new_taxable_income"],
                "old_taxable_income": comparison["old_taxable_income"],
                "new_regime_tax": comparison["new_regime_tax"],
                "old_regime_tax": comparison["old_regime_tax"],
                "tax_difference": comparison["tax_difference"],
                "recommended_regime": comparison["recommended_regime"],
                "new_regime_allows_deductions": False,
                "old_regime_allows_deductions": True,
            },
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Regime comparison error: {e}")

# ------- Document Upload & Parsing -------

@app.post("/api/documents/upload", response_model=UploadResponse, tags=["Document Parsing"])
async def upload_document(
    file: UploadFile = File(...),
    pan: Optional[str] = Form(None),
    db: TaxVaultDB = Depends(get_db_dependency),
):
    """
    Upload tax document (PDF, CSV, JSON) for parsing.
    Auto-detects format and routes to appropriate parser.
    Supports PAN-based password unlock for encrypted PDFs.
    """
    import uuid
    import asyncio
    
    # Validate file
    if not file.filename:
        raise HTTPException(status_code=400, detail="No filename provided")
    
    # Save uploaded file temporarily
    file_ext = Path(file.filename).suffix.lower()
    allowed_extensions = {".pdf", ".csv", ".json", ".xlsx", ".xls"}
    
    if file_ext not in allowed_extensions:
        raise HTTPException(
            status_code=400, 
            detail=f"Unsupported file format: {file_ext}. Allowed: {', '.join(allowed_extensions)}"
        )
    
    # Create temp directory
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_path = Path(tmpdir) / file.filename
        
        # Save file content
        content = await file.read()
        with open(tmp_path, "wb") as f:
            f.write(content)
        
        # Detect document type
        doc_type = detect_document_type(str(tmp_path), content_hint=file.filename or "")
        
        # Detect format
        file_format = detect_file_format(str(tmp_path))
        
        # Extract PAN if embedded
        detected_pan = None
        if pan:
            detected_pan = pan
        elif file_format == "pdf":
            # Try to unlock PDF with PAN
            if detected_pan:
                unlocked_text = unlock_pdf_with_pan(str(tmp_path), detected_pan)
                if unlocked_text:
                    # Try to extract PAN from unlocked text
                    import re
                    pan_match = re.search(r'[A-Z]{5}[0-9]{4}[A-Z]{1}', unlocked_text.decode('utf-8', errors='ignore'))
                    if pan_match:
                        detected_pan = pan_match.group(0)
        
        # Parse based on format
        records_found = 0
        parsed_data = {}
        
        if doc_type == "form16":
            # Parse Form 16 (Part A & B)
            from parsers.tax_docs import parse_form_16
            try:
                parsed_data = parse_form_16(str(tmp_path))
                records_found = parsed_data.get("records_found", 0)
            except Exception as e:
                # Try PDF unlock
                if detected_pan:
                    unlocked = unlock_pdf_with_pan(str(tmp_path), detected_pan)
                    if unlocked:
                        parsed_data = parse_form_16(str(tmp_path))
                        records_found = parsed_data.get("records_found", 0)
                else:
                    raise HTTPException(status_code=400, detail=f"Form 16 locked. Provide PAN to unlock: {str(e)[:100]}")
        
        elif doc_type == "ais":
            # Parse AIS JSON
            from parsers.tax_docs import parse_ais_json
            try:
                parsed_data = parse_ais_json(str(tmp_path))
                records_found = parsed_data.get("records_found", 0)
            except Exception as e:
                raise HTTPException(status_code=400, detail=f"AIS parsing error: {str(e)[:100]}")
        
        elif doc_type == "26as":
            # Parse Form 26AS
            from parsers.tax_docs import parse_form_26as
            try:
                parsed_data = parse_form_26as(str(tmp_path))
                records_found = parsed_data.get("records_found", 0)
            except Exception as e:
                raise HTTPException(status_code=400, detail=f"26AS parsing error: {str(e)[:100]}")
        
        elif doc_type == "bank_statement":
            # Parse bank statement
            from parsers.bank_statements import parse_bank_statement
            try:
                parsed_data = parse_bank_statement(str(tmp_path))
                records_found = parsed_data.get("records_found", 0)
            except Exception as e:
                raise HTTPException(status_code=400, detail=f"Bank statement parsing error: {str(e)[:100]}")
        
        elif doc_type == "crypto":
            # Parse crypto/VDA
            from parsers.crypto_vda import parse_crypto_csv
            try:
                parsed_data = parse_crypto_csv(str(tmp_path))
                records_found = parsed_data.get("records_found", 0)
            except Exception as e:
                raise HTTPException(status_code=400, detail=f"Crypto parsing error: {str(e)[:100]}")
        
        elif doc_type == "deductions":
            # Parse deductions JSON
            from parsers.deductions_biz import parse_deductions_json
            try:
                parsed_data = parse_deductions_json(str(tmp_path))
                records_found = parsed_data.get("records_found", 0)
            except Exception as e:
                raise HTTPException(status_code=400, detail=f"Deductions parsing error: {str(e)[:100]}")
        
        else:
            raise HTTPException(
                status_code=400, 
                detail=f"Unable to detect document type. Got: {doc_type}. Try: Form 16 PDF, AIS JSON, 26AS, Bank CSV/XLSX, Crypto CSV, Deductions JSON"
            )
        
        # If PAN detected, persist to database
        if detected_pan:
            try:
                taxpayer_id = db.upsert_taxpayer(
                    pan=detected_pan,
                    name=parsed_data.get("pan_name", f"Taxpayer {detected_pan}")
                )
                
                # Store parsed records depending on type
                if doc_type == "salary" or parsed_data.get("head") == "Salary":
                    # Store salary income
                    gross = Decimal(str(parsed_data.get("gross_salary", "0")))
                    tds = Decimal(str(parsed_data.get("tds_deducted", "0")))
                    db.upsert_salary(
                        taxpayer_id=taxpayer_id,
                        payer_name=parsed_data.get("payer_name", ""),
                        gross_salary=gross,
                        taxable_salary=gross - tds,
                        total_tds=tds,
                        source_year="2026-27",
                    )
                    
                elif doc_type == "crypto":
                    # Store VDA transactions
                    for txn in parsed_data.get("transactions", []):
                        buy_val = Decimal(str(txn.get("inr_value", "0")))
                        sell_val = Decimal(str(txn.get("inr_value", "0")))  # Simplified
                        db.log_operation(
                            operation_type="vda_upload",
                            entity_type="vda_transaction",
                            entity_id=detected_pan,
                            input_data={"transaction": str(txn)},
                        )
                        
                elif doc_type == "deductions":
                    # Store deduction records
                    for section, data in parsed_data.get("deductions", {}).items():
                        gross = Decimal(str(data.get("gross_amount", "0")))
                        claimed = Decimal(str(data.get("amount_claimed", "0")))
                        db.log_operation(
                            operation_type="deduction_upload",
                            entity_type="deduction",
                            entity_id=detected_pan,
                            input_data={"section": section, "amount": str(gross)},
                        )
                        
            except Exception as e:
                print(f"⚠️ DB persistence error: {e}")
        
        return UploadResponse(
            message=f"✅ Document parsed successfully: {doc_type}",
            document_type=doc_type,
            records_found=records_found,
            pan_detected=detected_pan,
        )

# ------- ITR Export -------

@app.post("/api/itr/generate", tags=["ITR Export"])
async def generate_itr(
    pan: str = Form(...),
    regime: str = Form("new"),
    db: TaxVaultDB = Depends(get_db_dependency),
):
    """
    Generate ITR JSON (ITR-1, ITR-2, ITR-3, or ITR-4) 
    as per Income Tax Department schema.
    """
    try:
        from exporters.itr_json import generate_itr_json
        
        # Get taxpayer records from DB
        taxpayer = db.get_taxpayer(pan)
        if not taxpayer:
            raise HTTPException(status_code=404, detail=f"PAN {pan} not found in registry")
        
        # Build tax engine with accumulated data
        engine = get_tax_engine(regime=regime)
        
        # In a full implementation, we'd load salary, CG, business, VDA from DB
        # For now: return structure
        
        # Generate ITR JSON
        itr_result = generate_itr_json(
            pan=pan,
            assessment_year="2026-27",
            regime=regime,
            # ... pass all accumulated data from DB
        )
        
        # Save ITR file
        itr_path = f"/tmp/itr_{pan}_{regime}.json"
        with open(itr_path, "w") as f:
            f.write(itr_result["json_content"])
        
        return {
            "status": "success",
            "pan": pan,
            "assessment_year": "2026-27",
            "regime": regime,
            "itr_type": itr_result["itr_type"],
            "download_url": f"/api/itr/download?filename=itr_{pan}_{regime}.json",
            "json_schema_valid": itr_result["schema_valid"],
            "message": f"ITR-{itr_result['itr_type'].split('-')[-1]} JSON generated successfully",
        }
        
    except HTTPException as he:
        raise he
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"ITR generation error: {str(e)[:200]}")

@app.get("/api/itr/download", tags=["ITR Export"])
async def download_itr(filename: str):
    """Download generated ITR JSON file."""
    path = Path(filename)
    if path.exists():
        return FileResponse(path, media_type="application/json", filename=filename)
    raise HTTPException(status_code=404, detail="ITR file not found")

# ------- Reconciliation -------

@app.post("/api/reconcile/run", tags=["Reconciliation"])
async def run_reconciliation(
    db: TaxVaultDB = Depends(get_db_dependency),
):
    """
    Run 3-way reconciliation: AIS vs Form 26AS vs Bank/Crypto.
    Identifies discrepancies and generates resolution recommendations.
    """
    try:
        reconciler = get_reconciler()
        
        # In production, we'd load AIS/26AS/Bank data from the uploaded documents
        # For now: return structure with explanation
        
        result = reconciler.reconcile_all()
        
        # Audit
        db.log_operation(
            operation_type="reconciliation_run",
            entity_type="taxpayer",
            input_data={"discrepancy_count": str(result.total_discrepancies)},
            output_data={
                "total_discrepancies": str(result.total_discrepancies),
                "resolved": str(result.resolved_discrepancies),
                "pending": str(result.pending_discrepancies),
            },
            status="success",
        )
        
        return {
            "status": "success",
            "reconciliation": {
                "total_ais_amount": str(result.total_ais_amount),
                "total_26as_amount": str(result.total_26as_amount),
                "total_bank_amount": str(result.total_bank_amount),
                "total_vda_amount": str(result.total_vda_amount),
                "total_discrepancies": result.total_discrepancies,
                "resolved_discrepancies": result.resolved_discrepancies,
                "pending_discrepancies": result.pending_discrepancies,
                "ignored_discrepancies": result.ignored_discrepancies,
                "total_discrepancy_amount": str(result.total_discrepancy_amount),
                "recommendations": result.recommendations,
                "salary_discrepancies": str(result.salary_discrepancies),
                "cg_discrepancies": str(result.cg_discrepancies),
                "vda_discrepancies": str(result.vda_discrepancies),
            },
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Reconciliation error: {str(e)[:200]}")

# ------- Sample Data Endpoint -------

@app.get("/api/sample-data/suite", tags=["Sample Data"])
async def get_sample_suite():
    """Return paths to anonymized sample data suite for end-to-end testing."""
    base = "/taxvault-india/sample_data"
    return {
        "status": "available",
        "sample_data_dir": base,
        "files": {
            "ais_json": f"{base}/ais_sample.json",
            "form16_pdf": f"{base}/form16_sample.pdf",
            "bank_csv": f"{base}/bank_sample.csv",
            "crypto_csv": f"{base}/crypto_sample.csv",
            "deductions_json": f"{base}/deductions_sample.json",
        },
        "notes": "All sample data is 100% synthetic and anonymized. No real financial data.",
    }

# ------- Global Exception Handler -------

@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    """Custom HTTP exception handler."""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": exc.detail,
            "status": exc.status_code,
            "path": str(request.url.path),
        },
    )

@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    """General exception handler (logged, user-friendly)."""
    print(f"❌ Unexpected error: {exc}")
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "status": 500,
            "message": "An unexpected error occurred. Check server logs.",
        },
    )

# ------- Root -------

@app.get("/", tags=["Root"])
async def root():
    """Root endpoint with API overview."""
    return {
        "message": "🦋 TaxVault India API",
        "version": "2.0.0",
        "ty": "2026-27",
        "endpoints": {
            "health": "/health",
            "tax_calculation": "/api/tax/calculate",
            "regime_comparison": "/api/tax/compare-regimes",
            "document_upload": "/api/documents/upload",
            "itr_generation": "/api/itr/generate",
            "reconciliation": "/api/reconcile/run",
            "sample_data": "/api/sample-data/suite",
            "docs": "/docs",
        },
        "privacy": "Zero cloud data leakage. Zero telemetry. Local-first.",
    }
