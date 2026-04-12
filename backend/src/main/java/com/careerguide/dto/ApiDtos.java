package com.careerguide.dto;

import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;

import java.math.BigDecimal;
import java.util.List;

public class ApiDtos {

    @Data @Builder @NoArgsConstructor @AllArgsConstructor
    public static class CourseRecommendationResponse {
        private String id;
        private String title;
        private String provider;
        private String domain;
        private String description;
        private String url;
        private String level;
        private List<String> skillsCovered;
        private List<String> matchedMissingSkills;
        private String explanation;
        private int matchScore;
    }

    @Data @Builder @NoArgsConstructor @AllArgsConstructor
    public static class RegisterRequest {
        private String fullName;
        private String email;
        private String password;
        private String domain;
    }

    @Data @Builder @NoArgsConstructor @AllArgsConstructor
    public static class LoginRequest {
        private String email;
        private String password;
    }

    @Data @Builder @NoArgsConstructor @AllArgsConstructor
    public static class AuthResponse {
        private String token;
        private String userId;
        private String email;
        private String fullName;
        private String domain;
        private boolean onboardingComplete;
    }

    @Data @Builder @NoArgsConstructor @AllArgsConstructor
    public static class UserProfileResponse {
        private String id;
        private String fullName;
        private String email;
        private String domain;
        private boolean onboardingComplete;
        private List<UserSkillDto> skills;
    }

    @Data @Builder @NoArgsConstructor @AllArgsConstructor
    public static class UserSkillDto {
        private String skillId;
        private String skillName;
        private String category;
        private String domain;
        private BigDecimal proficiencyWeight;
    }

    @Data @Builder @NoArgsConstructor @AllArgsConstructor
    public static class UpdateSkillsRequest {
        private List<SkillInput> skills;

        @Data @NoArgsConstructor @AllArgsConstructor
        public static class SkillInput {
            private String skillName;
            private BigDecimal proficiencyWeight;
        }
    }

    @Data @Builder @NoArgsConstructor @AllArgsConstructor
    public static class QuizAnswer {
        private String skillName;
        private double proficiency; // 0–10 raw slider value
    }

    @Data @Builder @NoArgsConstructor @AllArgsConstructor
    public static class RecommendationResponse {
        private Long id;
        private String jobId;
        private String jobTitle;
        private String company;
        private String domain;
        private BigDecimal sgiScore;
        private BigDecimal finalScore;
        /** Cosine-only SGI score (content-based component). */
        private BigDecimal cfScore;
        /** Hybrid score = 0.6 * sgiScore + 0.4 * cfScore. */
        private BigDecimal hybridScore;
        private BigDecimal confidenceScore;
        /** Number of similar users used in the CF computation. */
        private Integer similarUserCount;
        private List<String> matchedSkills;
        private List<MissingSkillDto> missingSkills;
        private String explanation;

        @Data @NoArgsConstructor @AllArgsConstructor
        public static class MissingSkillDto {
            private String name;
            private double importance;
        }
    }

    @Data @Builder @NoArgsConstructor @AllArgsConstructor
    public static class SgiResponse {
        private String jobId;
        private String jobTitle;
        private BigDecimal sgiScore;
        private BigDecimal confidenceScore;
        private double readinessPercent;
        private List<String> matchedSkills;
        private List<String> missingSkills;
    }

    @Data @Builder @NoArgsConstructor @AllArgsConstructor
    public static class GapSkillDto {
        private String name;
        private String category;
        private String domain;
        private double importance;
    }

    @Data @Builder @NoArgsConstructor @AllArgsConstructor
    public static class DashboardResponse {
        private String fullName;
        private String domain;
        private double overallReadinessScore;
        private List<RecommendationResponse> topRecommendations;
        private List<UserSkillDto> userSkills;
    }

    /** Request body for POST /api/interactions. */
    @Data @Builder @NoArgsConstructor @AllArgsConstructor
    public static class InteractionRequest {
        /** The job or course ID the user interacted with. */
        private String jobId;
        /** VIEW | APPLY | COMPLETE_COURSE */
        private String interactionType;
        /** Optional: time spent in seconds. */
        private Integer durationSeconds;
    }

    /** Lightweight response for a logged interaction. */
    @Data @Builder @NoArgsConstructor @AllArgsConstructor
    public static class InteractionResponse {
        private Long id;
        private String userId;
        private String jobId;
        private String interactionType;
        private String timestamp;
        private boolean sgiRefreshTriggered;
    }
}
