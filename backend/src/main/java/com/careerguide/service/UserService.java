package com.careerguide.service;

import com.careerguide.dto.ApiDtos.*;
import com.careerguide.entity.*;
import com.careerguide.repository.*;
import lombok.RequiredArgsConstructor;
import org.springframework.security.core.Authentication;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.math.BigDecimal;
import java.util.List;
import java.util.stream.Collectors;

@Service
@RequiredArgsConstructor
public class UserService {

    private final UserRepository userRepository;
    private final UserSkillRepository userSkillRepository;
    private final SkillRepository skillRepository;

    public User getCurrentUser() {
        Authentication auth = SecurityContextHolder.getContext().getAuthentication();
        String email = auth.getName();
        return userRepository.findByEmail(email)
                .orElseThrow(() -> new RuntimeException("User not found"));
    }

    public UserProfileResponse getProfile() {
        User user = getCurrentUser();
        List<UserSkill> skills = userSkillRepository.findByUserId(user.getId());
        return buildProfileResponse(user, skills);
    }

    @Transactional
    public UserProfileResponse updateSkills(UpdateSkillsRequest req) {
        User user = getCurrentUser();
        userSkillRepository.deleteByUserId(user.getId());

        for (UpdateSkillsRequest.SkillInput input : req.getSkills()) {
            Skill skill = skillRepository.findByNameIgnoreCase(input.getSkillName())
                    .orElseGet(() -> skillRepository.save(Skill.builder()
                            .name(input.getSkillName())
                            .category("General")
                            .domain("Unknown")
                            .build()));

            UserSkill userSkill = UserSkill.builder()
                    .user(user)
                    .skill(skill)
                    .proficiencyWeight(input.getProficiencyWeight())
                    .build();
            userSkillRepository.save(userSkill);
        }

        List<UserSkill> updated = userSkillRepository.findByUserId(user.getId());
        return buildProfileResponse(user, updated);
    }

    private UserProfileResponse buildProfileResponse(User user, List<UserSkill> skills) {
        List<UserSkillDto> skillDtos = skills.stream().map(us -> UserSkillDto.builder()
                .skillId(us.getSkill().getId())
                .skillName(us.getSkill().getName())
                .category(us.getSkill().getCategory())
                .domain(us.getSkill().getDomain())
                .proficiencyWeight(us.getProficiencyWeight())
                .build()
        ).collect(Collectors.toList());

        return UserProfileResponse.builder()
                .id(user.getId())
                .fullName(user.getFullName())
                .email(user.getEmail())
                .domain(user.getDomain())
                .onboardingComplete(user.isOnboardingComplete())
                .skills(skillDtos)
                .build();
    }
}
