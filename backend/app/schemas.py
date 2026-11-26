"""Request/response models. Pydantic validates everything coming from the browser."""
from datetime import date
from typing import Literal

import pandas as pd
from pydantic import BaseModel, Field, model_validator


class PersonInput(BaseModel):
    gender: Literal["Male", "Female"]
    age: int = Field(ge=18, le=100, description="SleepSense is for adults (18+)")
    sleep_duration: float = Field(ge=0, le=14, description="Hours of sleep per day")
    sleep_quality: int = Field(ge=1, le=10, description="Self-rated, 1-10")
    activity: int = Field(ge=0, le=300, description="Minutes of physical activity per day")
    stress: int = Field(ge=1, le=10, description="Self-rated, 1-10")
    bmi: Literal["Normal", "Overweight", "Obese"]
    systolic: int = Field(ge=70, le=220)
    diastolic: int = Field(ge=40, le=140)
    heart_rate: int = Field(ge=30, le=200)
    daily_steps: int = Field(ge=0, le=50000)

    @model_validator(mode="after")
    def check(self):
        if self.diastolic >= self.systolic:
            raise ValueError("Diastolic BP must be lower than systolic BP")
        return self

    def to_features(self) -> dict:
        """Map browser field names to the dataset's column names."""
        return {
            "Gender": self.gender,
            "BMI Category": self.bmi,
            "Age": self.age,
            "Sleep Duration": self.sleep_duration,
            "Quality of Sleep": self.sleep_quality,
            "Physical Activity Level": self.activity,
            "Stress Level": self.stress,
            "Systolic BP": self.systolic,
            "Diastolic BP": self.diastolic,
            "Heart Rate": self.heart_rate,
            "Daily Steps": self.daily_steps,
        }

    def to_frame(self) -> pd.DataFrame:
        return pd.DataFrame([self.to_features()])


class ScreeningAnswers(BaseModel):
    """Yes/no answers of the doctor screening (see ml/screening.py)."""
    # STOP-BANG (sleep apnea)
    snoring: bool = False
    tired: bool = False
    observed: bool = False
    pressure: bool = False
    bmi_over_35: bool = False
    age_over_50: bool = False
    neck_over_40: bool = False
    male: bool = False
    # Insomnia criteria
    insomnia_symptoms: bool = False
    nights_3_plus: bool = False
    months_3_plus: bool = False
    daytime_impact: bool = False
    enough_opportunity: bool = True
    # Red flags
    drowsy_driving: bool = False
    restless_legs: bool = False
    sleep_attacks: bool = False
    dream_enactment: bool = False
    low_mood: bool = False


class ReportRequest(PersonInput):
    """A person plus (optionally) their screening answers for the PDF."""
    screening: ScreeningAnswers | None = None


class DiaryCreate(BaseModel):
    entry_date: date
    note: str = Field(default="", max_length=500)
    person: PersonInput


class AIConsultationRequest(BaseModel):
    person: PersonInput
    prediction: str = "None"
    confidence: float = 0.8
    probabilities: dict[str, float] = Field(default_factory=dict)
    explanation: list[dict] | None = None
    user_query: str | None = None
    language: Literal["en", "hi"] = "en"
    api_key: str | None = None


class AIConsultationResponse(BaseModel):
    consultation: str
    source: str
    is_live_gemini: bool
    language: str

