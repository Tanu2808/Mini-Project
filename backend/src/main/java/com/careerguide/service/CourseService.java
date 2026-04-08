package com.careerguide.service;

import com.careerguide.dto.ApiDtos.CourseRecommendationResponse;
import com.careerguide.entity.Course;
import com.careerguide.entity.User;
import com.careerguide.entity.UserSkill;
import com.careerguide.repository.CourseRepository;
import com.careerguide.repository.UserSkillRepository;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;

import java.util.*;
import java.util.stream.Collectors;

@Service
@RequiredArgsConstructor
public class CourseService {

    private final CourseRepository courseRepository;
    private final UserSkillRepository userSkillRepository;
    private final UserService userService;
    private final SgiService sgiService;

    /**
     * Returns course recommendations tailored to the user's missing skills.
     * Matches courses whose skills_covered overlap with the user's skill gaps.
     * Each recommendation includes an explanation of why it was recommended.
     */
    public List<CourseRecommendationResponse> getCourseRecommendations() {
        User user = userService.getCurrentUser();

        // Get user's existing skill names
        List<UserSkill> userSkills = userSkillRepository.findByUserId(user.getId());
        Set<String> userSkillNames = userSkills.stream()
                .map(us -> us.getSkill().getName().toLowerCase())
                .collect(Collectors.toSet());

        // Get all skill gap names (missing from user profile across all jobs)
        List<String> gapSkillNames = sgiService.getSkillGap().stream()
                .map(g -> g.getName().toLowerCase())
                .collect(Collectors.toList());

        // Get courses relevant to user's domain first, then all
        List<Course> courses = new ArrayList<>();
        if (user.getDomain() != null && !user.getDomain().isBlank()) {
            courses.addAll(courseRepository.findByDomainIgnoreCase(user.getDomain()));
        }
        // Also include other domain courses if we don't have enough
        if (courses.size() < 5) {
            List<Course> allCourses = courseRepository.findAll();
            allCourses.forEach(c -> {
                if (courses.stream().noneMatch(ec -> ec.getId().equals(c.getId()))) {
                    courses.add(c);
                }
            });
        }

        // Score each course: count how many of the course's skills are in the user's gap list
        List<CourseRecommendationResponse> results = courses.stream()
                .map(course -> {
                    List<String> covered = course.getSkillsCovered() == null ? List.of() : course.getSkillsCovered();
                    List<String> matchedGapSkills = covered.stream()
                            .filter(s -> gapSkillNames.contains(s.toLowerCase()))
                            .collect(Collectors.toList());
                    List<String> alreadyHave = covered.stream()
                            .filter(s -> userSkillNames.contains(s.toLowerCase()))
                            .collect(Collectors.toList());

                    int matchScore = matchedGapSkills.size();

                    String explanation = buildCourseExplanation(course, matchedGapSkills, alreadyHave);

                    return CourseRecommendationResponse.builder()
                            .id(course.getId())
                            .title(course.getTitle())
                            .provider(course.getProvider())
                            .domain(course.getDomain())
                            .description(course.getDescription())
                            .url(course.getUrl())
                            .level(course.getLevel())
                            .skillsCovered(covered)
                            .matchedMissingSkills(matchedGapSkills)
                            .explanation(explanation)
                            .matchScore(matchScore)
                            .build();
                })
                .filter(r -> r.getMatchScore() > 0)
                .sorted(Comparator.comparingInt(CourseRecommendationResponse::getMatchScore).reversed())
                .limit(8)
                .collect(Collectors.toList());

        return results;
    }

    public List<Course> getAllCourses(String domain) {
        if (domain != null && !domain.isBlank()) {
            return courseRepository.findByDomainIgnoreCase(domain);
        }
        return courseRepository.findAll();
    }

    private String buildCourseExplanation(Course course, List<String> matchedGapSkills, List<String> alreadyHave) {
        StringBuilder sb = new StringBuilder();
        sb.append("\"").append(course.getTitle()).append("\" by ").append(course.getProvider()).append(" is recommended because ");

        if (!matchedGapSkills.isEmpty()) {
            sb.append("it covers ").append(matchedGapSkills.size())
              .append(" skill(s) you need to develop: ")
              .append(String.join(", ", matchedGapSkills)).append(". ");
        }

        if (!alreadyHave.isEmpty()) {
            sb.append("You already have some foundation in: ")
              .append(String.join(", ", alreadyHave)).append(", which will help you progress faster. ");
        }

        sb.append("This ").append(course.getLevel()).append("-level course will directly strengthen your career readiness.");
        return sb.toString();
    }
}
