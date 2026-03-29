package com.careerguide.service;

import com.careerguide.dto.ApiDtos.*;
import com.careerguide.entity.*;
import com.careerguide.repository.*;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.math.BigDecimal;
import java.math.RoundingMode;
import java.util.List;

@Service
@RequiredArgsConstructor
public class OnboardingService {

    private final UserRepository userRepository;
    private final UserSkillRepository userSkillRepository;
    private final SkillRepository skillRepository;
    private final RecommendationService recommendationService;
    private final UserService userService;

    @Transactional
    public void processQuiz(List<QuizAnswer> answers) {
        User user = userService.getCurrentUser();

        // Clear existing skills
        userSkillRepository.deleteByUserId(user.getId());

        for (QuizAnswer answer : answers) {
            if (answer.getProficiency() <= 0) continue;

            // Normalize 0-10 slider to 0.0-1.0 proficiency weight
            BigDecimal weight = BigDecimal.valueOf(answer.getProficiency() / 10.0)
                    .setScale(2, RoundingMode.HALF_UP);

            Skill skill = skillRepository.findByNameIgnoreCase(answer.getSkillName())
                    .orElseGet(() -> skillRepository.save(Skill.builder()
                            .name(answer.getSkillName())
                            .category("General")
                            .domain(user.getDomain())
                            .build()));

            userSkillRepository.save(UserSkill.builder()
                    .user(user)
                    .skill(skill)
                    .proficiencyWeight(weight)
                    .build());
        }

        // Mark onboarding complete
        user.setOnboardingComplete(true);
        userRepository.save(user);

        // Trigger first recommendation generation
        try {
            recommendationService.refreshRecommendations(user.getId());
        } catch (Exception e) {
            // Log but don't fail onboarding if AI service is down
            System.err.println("Could not generate initial recommendations: " + e.getMessage());
        }
    }
}
